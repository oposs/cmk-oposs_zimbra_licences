# Checkmk Zimbra Licences Plugin

[![CI](https://github.com/oposs/cmk-oposs_zimbra_licences/actions/workflows/ci.yml/badge.svg)](https://github.com/oposs/cmk-oposs_zimbra_licences/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/oposs/cmk-oposs_zimbra_licences)](https://github.com/oposs/cmk-oposs_zimbra_licences/releases/latest)

Counts Zimbra licences per domain, per licence class (BE, PE, SE), per COS
and in total. An agent plugin on the Zimbra host reads the newest account
report of ZURT (Zimbra Usage Reporting Tool) and passes the rows to Checkmk
without the e-mail addresses. Checkmk does the counting. The plugin needs
only the Python 3 standard library.

## Features

- `Zimbra Licences Summary`: totals per class, feature counts, ZURT version,
  CSV file name, data age.
- `Zimbra Licences <domain>`: accounts per class and total for each domain,
  with a stacked graph. Optional feature counts.
- `Zimbra COS <cos>`: the same for each class of service.
- WARN at 26 hours and CRIT at 48 hours of data age, CRIT when ZURT's CSV
  export is switched off, CRIT for a domain or COS that left the data.
- No count metrics while the data is older than the CRIT level, so the
  graphs show a gap instead of old numbers.
- Rules for discovery (which domains and COS get a service), for levels and
  for the features to count.
- Agent bakery rule that deploys the plugin.

## Requirements

- Checkmk 2.3.0p1 or later. The bakery rule needs an edition with the agent
  bakery.
- Python 3.8 or later on the Zimbra host.
- ZURT installed on the Zimbra host, with `account.level.data=true`.

## Download

Get `oposs_zimbra_licences-X.Y.Z.mkp` from the
[GitHub releases page](https://github.com/oposs/cmk-oposs_zimbra_licences/releases).

## Installation

### MKP package

Through the GUI: **Setup > Extension packages > Upload package**.

On the command line, as the site user:

```sh
mkp add oposs_zimbra_licences-X.Y.Z.mkp
mkp enable oposs_zimbra_licences X.Y.Z
```

### From source

As the site user, in a checkout of this repository:

```sh
cp -r local/* ~/local/
omd restart apache
```

## ZURT prerequisite

ZURT writes its CSV only with `account.level.data=true` in
`/opt/zurt/conf/zurt.properties`. On the Zimbra host:

```sh
grep account.level.data /opt/zurt/conf/zurt.properties
sed -i 's/^account.level.data=.*/account.level.data=true/' /opt/zurt/conf/zurt.properties
systemctl restart zurt
```

ZURT upgrades itself weekly (`/etc/cron.d/zurt`) and the upgrade can reset
the file to `false`. The summary service then goes CRIT with
`ZURT CSV export is switched off (account.level.data=false in zurt.properties)`.

## Configuration

### Agent bakery

1. Create the rule **Zimbra licences (Linux)** under
   **Setup > Agents > Windows, Linux, Solaris, AIX > Agent rules**.
2. Set the fields. **Deploy the Zimbra licences plugin** is required and
   defaults to yes. The others are optional:
   - **Interval**: How often the plugin runs; the agent caches its output in
     between. At least 5 minutes, at most 24 hours. Default 1 hour.
   - **ZURT data directory**: Default `/opt/zurt/data`.
   - **ZURT configuration directory**: Default `/opt/zurt/conf`.
3. Bake and deploy the agents.

The rule writes `/etc/check_mk/oposs_zimbra_licences.json` on the host.

### Manual agent deployment

```sh
cp oposs_zimbra_licences /usr/lib/check_mk_agent/plugins/3600/
chmod 755 /usr/lib/check_mk_agent/plugins/3600/oposs_zimbra_licences
```

Without the configuration file the plugin uses the default directories.
The script is in the MKP under `agents/plugins/oposs_zimbra_licences`.

### Cutover from the old local check

The Perl local check `zimbralicreport`
(`/usr/lib/check_mk_agent/local/3600/zimbralicreport`) produces the service
names `Zimbra Licences Summary` and `Zimbra Licences <domain>`, which collide
with the services of this plugin. Remove it before the new services are
discovered:

```sh
rm /usr/lib/check_mk_agent/local/3600/zimbralicreport
```

Then run a service discovery on the host. The metric history of the old
check is not carried over.

### Service discovery

The summary service is discovered when the agent sends its section. The rule
**Zimbra Licences discovery** (**Setup > Services > Discovery rules**)
turns the domain and the COS services on or off and limits them with
regular expressions to include and to exclude.

Accounts of a class other than BE, PE and SE show as `other N` and put the
domain and summary services on WARN, because they cannot be billed. Rows of
the CSV that the agent could not read put every service on WARN. Feature
columns that ZURT adds later are not counted until the plugin knows them.

### Check rules

Under **Setup > Services > Service monitoring rules**:

- **Zimbra Licences Summary**: data age levels (default WARN 26 hours, CRIT
  48 hours), upper levels per class and total, features to count (default:
  all).
- **Zimbra Licences per domain**: the same, features default to none.
- **Zimbra Licences per COS**: data age levels and upper levels per class and
  total.

## Service output

Domain and COS services show `BE 12, PE 3, SE 0, total 15 (data from
2026-12-17 23:30)`. The time is the modification time of the CSV in the
local time of the site.

Billing reads the current value of the domain service on the cutoff date.
The metrics (`oposs_zimbra_licences_be`, `_pe`, `_se`, `_other`, `_total`,
`_data_age` and `_feature_<name>`) serve trends. The graph
**Zimbra accounts per licence class** stacks BE, PE, SE and other.

A domain or COS that no longer appears in the data goes CRIT with
`domain not found in ZURT data` or `COS not found in ZURT data`. Remove the
service by hand. When the agent reports an error or the export is switched
off, every service shows that message instead.

Keep the automatic removal of vanished services in periodic service
discovery switched off for the Zimbra host. A ZURT error at discovery time
would otherwise remove every domain service. Vanished domains are reported
CRIT instead.
