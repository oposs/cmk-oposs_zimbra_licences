# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### New

### Changed

### Fixed

## 1.0.0 - 2026-12-19

### New

- The plugin is on the Checkmk Exchange (exchange.checkmk.com). Checkmk reviews each upload before the Exchange shows it.

## 0.4.0 - 2026-12-18

### New

- The licence class BEP, Business Email Edition Plus, which counted as "other" before.
- The accounts that need an Outlook (EWS) licence, in total and per domain: as a number in the texts and as a line in the graphs. They are already counted in their edition, so the total does not change.

### Changed

- The bar in the service list is divided into the licence classes, in the colours of the graphs.
- There is no class "other" any more, neither in the texts nor in the graphs. An unknown licence class shows with the code ZURT uses and no longer puts the service on WARN.
- The title of a domain graph is only the domain.
- The service text and the lines per domain spell out the licence names; the lines per domain leave out counts of 0.

## 0.3.1 - 2026-12-18

### Changed

- The graphs and the rule spell out the licence classes: Business Email Edition, Professional Edition and Standard Edition. The metric history is kept.

## 0.3.0 - 2026-12-18

### New

- One graph per domain in the service `Zimbra Licenses`, stacked by licence class, and the counts per domain in its details. Restart the web interface (`omd restart apache`) after the first check and after a new domain appears.

### Changed

- The services per domain (`Zimbra Licences <domain>`) and the rules "Zimbra Licences per domain" and "Zimbra Licences discovery" are gone; run a service discovery after the upgrade. A domain that leaves the data no longer raises an alarm.
- The feature counts and their graphs are gone.

## 0.2.0 - 2026-12-18

### Changed

- The service `Zimbra Licences Summary` is now `Zimbra Licenses`. Its metric history starts anew; run a service discovery after the upgrade.
- The services per COS (`Zimbra COS <cos>`) and the rule "Zimbra Licences per COS" are gone. The domain services with their graphs stay as they are.

## 0.1.0 - 2026-12-18

### New

- Checkmk plugin for Zimbra licence counts from ZURT: services per domain, per COS and a summary, with stacked graphs per licence class,
  data age levels, rules and an agent bakery rule. The agent never sends e-mail addresses.
