# Multiple SMS Gateway (`oe_sms`)

Odoo 19 module that sends SMS through Iranian providers or the default Odoo IAP service.

## Providers

- Ghasedak
- Kavenegar
- MeliPayamak
- Asanak
- Faraz SMS (`farazsms`)
- Odoo IAP

## Configuration

Open **Settings → SMS** and choose the provider.

Common fields:

- **SMS Provider**: gateway used for outgoing messages
- **SMS API Key**: access key for providers that authenticate with a key
- **SMS originator**: sender line / originator number
- **SMS user** / **SMS password**: used by providers that authenticate with credentials

## Faraz SMS

Faraz SMS uses the official web service at `https://api.iranpayamak.com`.

Authentication is **not** username/password. Create an access key in the Faraz SMS panel and send it in the case-sensitive HTTP header `Api-Key`, together with `Content-Type: application/json` and `Accept: application/json`.

### Settings

| Setting | Faraz SMS usage |
| --- | --- |
| SMS Provider | `Faraz SMS` |
| SMS API Key | Access key (`Api-Key`) |
| SMS originator | Line number (`line_number`) |
| SMS number format | `english` or `persian` (default: `english`) |

### Sending

Odoo SMS messages are sent with the simple SMS endpoint:

- `POST https://api.iranpayamak.com/ws/v1/sms/simple`
- JSON body: `text`, `recipients`, `line_number`, `number_format`

Recipient numbers are normalized to `09xxxxxxxxx` before sending.

Pattern / OTP messages use:

- `POST https://api.iranpayamak.com/ws/v1/sms/pattern`
- JSON body: `code`, `recipient`, `attributes`, `line_number`, `number_format`

The standard Odoo SMS flow sends simple text. Pattern sending is available on the Faraz SMS API helper for customizations that already have a pattern code and attributes.

Account credit can be read from:

- `GET https://api.iranpayamak.com/ws/v1/account/balance`

Official documentation: [https://docs.farazsms.com](https://docs.farazsms.com)
