# Материалы API АВР ИС ЭСФ (результат ресёрча 23.06.2026)

Здесь — извлечённые из **публичного** SDK КГД артефакты, нужные для реализации
интеграции. Вывод ресёрча: схема и документация **общедоступны**, отдельного
«секретного» SDK запрашивать у КГД не требуется.

## Источники

- **SDK (комплект разработчика)**, публичная ссылка с сайта КГД:
  `https://kgd.gov.kz/sites/default/files/ftpdata/ESF/sdk-10-08-23.zip` (~178 МБ).
  Внутри: `Документация по API АВР.pdf` (1.2 МБ), `api-wsdl/AwpWebService.wsdl`,
  `api-wsdl/xsd/Awp/AwpV1.xsd`, приложение генерации подписи, шаблоны XML.
- **Живой WSDL тестового контура** (доступен без ключа, для интроспекции):
  `https://test3.esf.kgd.gov.kz:8443/esf-web/ws/api1/AwpWebService?wsdl`
- Страница КГД «API-интерфейс… с модулем Виртуальный склад»:
  `https://kgd.gov.kz/ru/content/api-interfeys-web-prilozheniya-elektronnye-scheta-faktury-s-modulem-virtualnyy-sklad-1`

Скопированы в репозиторий (для офлайн-работы):
- `AwpWebService.wsdl` — транспортный контракт (SOAP-операции, конверт).
- `SessionService.wsdl` — контракт сервиса сессий (`createSession`/`closeSession` и др.).
- `xsd/AwpV1.xsd` — схема **тела** акта (`awpBody`), нужна для реального маппера (todo 016).

> **Провенанс WSDL (выверено 23.06.2026, todo 028).** `AwpWebService.wsdl` и
> `SessionService.wsdl` выгружены **с живого тест-контура** `test3.esf.kgd.gov.kz`
> (он отдаёт WSDL без ключа). Это сделано намеренно: WSDL из публичного SDK-архива
> `sdk-10-08-23.zip` оказался **старее** и не содержал ряда операций, реально
> присутствующих на контуре (`queryAwp`, `queryAwpErrorById`). Версия в репозитории
> теперь совпадает с контуром. Рантайм всё равно строит клиента по live-URL
> (`{base_url}/esf-web/ws/api1/...?wsdl`, см. `config/settings.py`); файлы в репозитории —
> офлайн-референс для интроспекции/тестов.

PDF-документацию в репозиторий не кладём (вес); качается по ссылке выше.

## Транспорт: SOAP-операции AwpWebService

Полный список операций (порт binding), подтверждён по `AwpWebService.wsdl` с контура:

| Операция | Назначение |
|---|---|
| `uploadAwp` | отправить (зарегистрировать) акт |
| `queryViewAwp` | «прочитать» акт (обязательно перед сменой статуса) |
| `queryAwpStatusById` | статус акта по id |
| `changeStatus` | сменить статус (подтвердить/отклонить/отозвать) |
| `queryAwpErrorById` | ошибки валидации акта по id (доп. источник ошибок, см. ниже) |
| `queryAwp` / `queryAwpById` / `queryUpdate` / `queryDeleteAwp` / `queryAwpHistoryById` | выборки/история |

### Конверт отправки (`AwpUploadInfo`)

```
AwpUploadInfo(
  awpBody: string,            # XML самого акта по схеме AwpV1.xsd
  version: awpVersion,        # enum: "AwpV1"
  signature: string,          # ЭЦП (подписанный awpBody)
  signatureType: SignatureType,   # enum: COMPANY | OPERATOR
  senderSignerName: string,
  autoCalculating: boolean,   # false — если суммы считаем сами (избегаем расхождений округления)
)
```

### Смена статуса (`AwpActionInfo`)

```
AwpActionInfo(
  awpActionBody: string,   # XML действия по документу (схема — в AwpV1.xsd/PDF)
  awpVersion: awpVersion,
  ...
)
```

### Ошибки валидации (`AwpUploadResult` / `AwpError`)

Два источника ошибок валидации (оба подтверждены по WSDL):
1. **Синхронно** — ответ `uploadAwp` (`AwpUploadResult.errorList/error`, тип `Error`).
   Это основной вход для todo 018, реализовано в `EsfSoapClient._parse_upload_response`.
2. **По id** — операция `queryAwpErrorById` → `AwpError(awpId, errors/error)`. Доступна
   на контуре (есть в WSDL), пока **не используется** в коде — может понадобиться для
   отложенной/асинхронной валидации (см. todo 030).

## Тело акта (`AwpV1.xsd`) — ключевые сущности

- `AwpSenderParticipant` / `AwpRecipientParticipant` — отправитель/получатель:
  `tin`, `name`, `address`, `bankDetails` (bank/bik/iik), `kbe`, `nonResident`,
  `branchTin`, реквизиты сертификата.
- `AwpContract` — договор: `number`, `date`, `isContract`.
- `AwpWork` (в `worksPerformed/works`) — строка работ: `name`, `measureUnitCode`,
  `quantity`, `unitPriceWithoutTax`, `sumWithoutTax`, `ndsRate`, `ndsAmount`,
  `sumWithTax`, `performedDate`, `turnoverSize`.
- Итоги акта: `totalSumWithoutTax`, `totalNdsAmount`, `totalSumWithTax`,
  `totalTurnoverSize`; `currencyCode`, `registrationNumber`, `number`, `date`.

> Первый потребитель — **не плательщик НДС** (см. корневой README), поэтому
> `ndsRate`/`ndsAmount` = 0; модель домена (todo 004) подлежит ревизии под эти поля.

## Подпись: NCANode `/xml/sign` (подтверждён контракт)

`POST {ncanode}/xml/sign`
```json
{ "xml": "<awp>...</awp>",
  "signers": [{ "key": "<base64 p12>", "password": "...", "keyAlias": "..." }],
  "clearSignatures": false, "trimXml": true }
```
Ответ: `{ "status": 200, "message": "OK", "xml": "<awp>...<Signature/>...</awp>" }`.
Текущая реализация `NcanodeSigner` этому контракту соответствует (todo 021 закрыт).

## Аутентификация и отправка (полный поток, из «Документация по API АВР.pdf»)

Все операции АВР используют `sessionId` (наследуют `AbstractSessionAwareRequest`).
Сессия выдаётся отдельным сервисом.

### SessionService — `…/esf-web/ws/api1/SessionService`

| Метод | Запрос → Ответ |
|---|---|
| `createSession` | `CreateSessionRequest` → `CreateSessionResponse{sessionId}` |
| `closeSession` | `CloseSessionRequest{sessionId}` → `CloseSessionResponse` |
| `currentSessionStatus` | `{sessionId}` → `{status}` |

Полный список операций в `SessionService.wsdl` шире (помимо перечисленных используемых):
`createSessionSigned`, `closeSessionByCredentials`, `closeSessionBySignedCredentials`,
`currentUser`, `currentUserProfiles` — для текущей интеграции не нужны.

`CreateSessionRequest`:
- `tin` (String, **обяз.**) — БИН предприятия, от имени которого действует пользователь;
- `x509Certificate` (String, **обяз.**) — PEM (Base64) X.509 сертификата НУЦ РК для
  аутентификации/авторизации (открытая часть ключа ЭЦП);
- `projectCode` (Long, опц.), `businessProfileType` (опц.), `sourceType` (опц. — для ERP
  есть значения `ERP_1C`/`ERP_SAP`/`OTHER`).

### Поток выписки акта

1. `createSession(tin, x509Certificate)` → `sessionId`. (Аутентификация — ключом ЭЦП ГОСТ-2015.)
2. Сформировать `awpBody` (XML по `AwpV1.xsd`) → **подписать через NCANode** (`/xml/sign`).
3. `uploadAwp(awpInfoList=[AwpUploadInfo{awpBody=подписанный XML, version=AwpV1,
   signature, signatureType=COMPANY|OPERATOR, senderSignerName, autoCalculating=false}],
   x509Certificate, sessionId)` → `UploadAwpResponse` (рег. номер / ошибки валидации).
4. `queryViewAwp` / `queryAwpStatusById` — опрос статуса; `changeStatus` — смена статуса.
5. `closeSession(sessionId)`.

> Для шагов 1–3 нужен ключ ЭЦП (подпись `createSession` и `awpBody`) и доступ к контуру.
> Это и есть содержание задач 017 (живые вызовы) и 018 (реальные коды ошибок), плюс 026
> (подтверждение namespace-сериализации `awpBody`).

## Что действительно осталось внешним (нужно от заказчика)

Только **ключ ЭЦП ТОО (ГОСТ-2015, p12) + учётка/доступ к тест-контуру
`test3.esf.kgd.gov.kz`** — для живой аутентификации, подписи и отправки (end-to-end
прогон). Сам код маппера/клиента/ошибок пишется по схемам выше **без ключа**.
