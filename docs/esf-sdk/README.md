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
- `xsd/AwpV1.xsd` — схема **тела** акта (`awpBody`), нужна для реального маппера (todo 016).

PDF-документацию в репозиторий не кладём (вес); качается по ссылке выше.

## Транспорт: SOAP-операции AwpWebService

Имена операций (порт binding):

| Операция | Назначение |
|---|---|
| `uploadAwp` | отправить (зарегистрировать) акт |
| `queryViewAwp` | «прочитать» акт (обязательно перед сменой статуса) |
| `queryAwpStatusById` | статус акта по id |
| `changeStatus` | сменить статус (подтвердить/отклонить/отозвать) |
| `queryAwpErrorById` | ошибки валидации акта (для маппинга ошибок, todo 018) |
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

Результат регистрации содержит `errorList/error` (тип `Error`); по id —
`queryAwpErrorById` → `AwpError(awpId, errors/error)`. Это вход для todo 018.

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

## Что действительно осталось внешним (нужно от заказчика)

Только **ключ ЭЦП ТОО (ГОСТ-2015, p12) + учётка/доступ к тест-контуру
`test3.esf.kgd.gov.kz`** — для живой аутентификации, подписи и отправки (end-to-end
прогон). Сам код маппера/клиента/ошибок пишется по схемам выше **без ключа**.
