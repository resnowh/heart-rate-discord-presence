# Documentation Language Policy

## Supported languages

User-facing documentation follows the languages supported by the application:

- English (`en`)
- Simplified Chinese (`zh-CN`)
- Japanese (`ja`)

The locale resources under `src/heart_rate_presence/locales` are the source of
truth for the currently supported application languages.

## README files

- `README.md` is the canonical English README and the default GitHub landing
  page.
- `README.zh-CN.md` is the complete Simplified Chinese translation.
- `README.ja.md` is the complete Japanese translation.
- Every README starts with links to all supported README languages.

The three files must keep the same user-facing feature scope, configuration
examples, commands, status statements, limitations, and safety boundaries.
Translations may use natural phrasing and do not need to be line-for-line
identical.

## Maintenance rules

1. A change to user-visible behavior, setup, configuration, data-source
   support, packaging, or troubleshooting must update all supported README
   languages in the same pull request.
2. Configuration keys, commands, paths, class names, and protocol addresses
   remain unchanged inside translations.
3. `README.md` is updated first when resolving conflicting or stale content;
   translations are then synchronized with its meaning.
4. When the application adds a supported language, add a complete localized
   README and add its language switch link to every README in the same change.
5. When an application language is removed, document the migration and remove
   its README only as part of the same reviewed change.
6. A localized README must not claim a feature, test result, device, or release
   status that is absent from the English canonical README.
7. `CONFIGURABLE_PORTABLE_MVP.md` is the authoritative contract for the active
   Settings/portable milestone and the paused automatic-update design. README
   files must distinguish planned behavior from the current build.

## Technical documents

Technical documents under `docs/` currently use English as the canonical
engineering language. User-facing material promoted out of these documents
must be reflected in every supported README language.

Additional localized technical documents may be added later using the same
locale suffixes, for example `TEST_PLAN.zh-CN.md`. Until such files exist, the
README translations should link to the English technical source and state that
it is canonical.

## Review checklist

- Language switch links resolve to existing files.
- Headings cover equivalent user-facing topics in all README versions.
- JSON examples parse and use the current configuration keys.
- PowerShell commands match the scripts in the repository.
- Test counts and implementation status match the latest verified project
  state.
- Files are UTF-8 and contain no corrupted replacement characters.
