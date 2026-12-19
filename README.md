# Checkmk Zimbra Licences Plugin

[![CI](https://github.com/oposs/cmk-oposs_zimbra_licences/actions/workflows/ci.yml/badge.svg)](https://github.com/oposs/cmk-oposs_zimbra_licences/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/oposs/cmk-oposs_zimbra_licences)](https://github.com/oposs/cmk-oposs_zimbra_licences/releases/latest)

Counts the licences of a Zimbra installation and shows them in one Checkmk
service, with a stacked graph for the total and one for each domain. The licence
classes are Business Email Edition (BE), Business Email Edition Plus (BEP),
Professional Edition (PE) and Standard Edition (SE); the Outlook (EWS) licences
are counted as well.

An agent plugin on the Zimbra host reads the newest account report of ZURT
(Zimbra Usage Reporting Tool) and passes the rows to Checkmk without the e-mail
addresses. Checkmk does the counting. The plugin needs only the Python 3
standard library.

The service in the list, with a bar that is divided into the licence classes:

![The service Zimbra Licenses in the service list](docs/images/zimbra-licenses-service.png)

Its graphs, here the total and two domains:

![Stacked graphs of the service Zimbra Licenses: the total and two domains](docs/images/zimbra-licenses.png)

## Features

- One service, `Zimbra Licenses`: accounts per class and total, counts per
  domain in the details, ZURT version, CSV file name, data age.
- A graph of the whole installation and one graph per domain, each stacked by
  licence class, with a line for the accounts that need an Outlook (EWS)
  licence.
- WARN at 26 hours and CRIT at 48 hours of data age, CRIT when ZURT's CSV
  export is switched off.
- No count metrics while the data is older than the CRIT level, so the
  graphs show a gap instead of old numbers.
- Rule for the levels.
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
the file to `false`. The service then goes CRIT with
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
(`/usr/lib/check_mk_agent/local/3600/zimbralicreport`) counts the same
accounts in services of its own. Remove it:

```sh
rm /usr/lib/check_mk_agent/local/3600/zimbralicreport
```

Then run a service discovery on the host. The metric history of the old
check is not carried over.

### Upgrade from 0.1.0 or 0.2.0

Earlier versions had a service per domain, and 0.1.0 also one per COS. Before
the upgrade, delete the rules under **Zimbra Licences per domain**,
**Zimbra Licences per COS** and **Zimbra Licences discovery**. After it, run a
service discovery on the host, which removes these services. Their metric
history is not carried over.

### Graphs per domain

Checkmk learns the names of graphs when its web interface starts. The check
keeps the domains it has seen in
`~/var/check_mk/oposs_zimbra_licences/domains.json`, and the graphs are built
from that file. Restart the web interface as the site user once the service has
been checked for the first time, and after a new domain appears:

```sh
omd restart apache
```

Until then Checkmk shows a separate graph for each metric of the domain.

In a distributed setup the file is written on the site that monitors the host.
Copy it to the same path on the central site and restart the web interface
there.

### Check rule

**Setup > Services > Service monitoring rules > Zimbra Licenses** sets the data
age levels (default WARN 26 hours, CRIT 48 hours) and upper levels per class and
total for the whole installation.

## Service output

The service shows `Business Email Edition 12, Professional Edition 3, Standard
Edition 0, total 15, Outlook (EWS) 3 (data from 2026-12-17 23:30)`.
The time is the modification time of the CSV in the local time of the site. The
details have one line per domain, for example `example.com: Business Email
Edition 2, Professional Edition 1, total 3, Outlook (EWS) 1`. Counts of 0 are
left out there.

Outlook (EWS) is licensed on top of an edition. Its number is the accounts with
`zimbraFeatureEwsEnabled`, which are also counted in their edition, so it is not
part of the total and shows as a line in the graphs.

Billing reads these lines on the cutoff date. The metrics
(`oposs_zimbra_licences_be`, `_bep`, `_pe`, `_se`, `_total`, `_ews`, `_data_age` and
`_domain_<domain>_<class>`) serve trends.

An account of a licence class the plugin does not know counts in the total and
shows with the code ZURT uses, for example `XYZ 1`. This does not change the
state. Rows of the CSV that the
agent could not read put the service on WARN. When the agent reports an error or the
export is switched off, the service shows that message instead of the counts.

A domain that no longer appears in the data drops out of the details, and its
graph disappears. There is no alarm for it.
