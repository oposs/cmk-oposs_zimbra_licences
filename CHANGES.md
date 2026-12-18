# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### New

### Changed

### Fixed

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
