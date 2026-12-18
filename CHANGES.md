# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### New

### Changed

### Fixed

## 0.2.0 - 2026-12-18

### Changed

- The service `Zimbra Licences Summary` is now `Zimbra Licenses`. Its metric history starts anew; run a service discovery after the upgrade.
- The services per COS (`Zimbra COS <cos>`) and the rule "Zimbra Licences per COS" are gone. The domain services with their graphs stay as they are.

## 0.1.0 - 2026-12-18

### New

- Checkmk plugin for Zimbra licence counts from ZURT: services per domain, per COS and a summary, with stacked graphs per licence class,
  data age levels, rules and an agent bakery rule. The agent never sends e-mail addresses.
