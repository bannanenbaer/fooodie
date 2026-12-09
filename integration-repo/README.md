<p align="center"><img src="https://raw.githubusercontent.com/bannanenbaer/fooodie/main/images/logo.png" alt="Fooodie" width="420"></p>

<h1 align="center">Fooodie – Home Assistant integration</h1>

> [!IMPORTANT]
> **This repository is a mirror.** It is generated automatically from
> [bannanenbaer/fooodie](https://github.com/bannanenbaer/fooodie) with every release – nothing is edited here, and
> changes made here would be overwritten. Please open **issues** and **pull requests** in the main repository:
> [issues](https://github.com/bannanenbaer/fooodie/issues) · [pull requests](https://github.com/bannanenbaer/fooodie/pulls).

<p align="center">
  Plan the family's meals together – import recipes, plan the week, let everyone vote,<br>
  cook step by step and fill the shopping list, all inside Home Assistant.
</p>

This repository holds the **Fooodie integration for [HACS](https://hacs.xyz)** – for Home Assistant Container or Core
(no apps there), or if you prefer an integration to the app. It is published automatically with every Fooodie release
from the main repository **[bannanenbaer/fooodie](https://github.com/bannanenbaer/fooodie)**, where the code is
developed, tested and documented.

## Installation
[![Open Fooodie in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=bannanenbaer&repository=fooodie-integration&category=integration)

1. Install HACS if you have not yet ([instructions](https://hacs.xyz/docs/use/)).
2. Click the button above – or in HACS: **⋮ → Custom repositories**, add
   `https://github.com/bannanenbaer/fooodie-integration` with the type **Integration**.
3. Download **Fooodie** in HACS and **restart Home Assistant**.
4. **Settings → Devices & services → Add integration → Fooodie** and confirm.
   [![Add the Fooodie integration](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=fooodie)
5. Open **Fooodie** in the sidebar. A Home Assistant administrator gets a guided setup.

Already installed from `bannanenbaer/fooodie`? In HACS remove that custom repository (your data in `/config/fooodie` stays),
add this one and download Fooodie again – the integration is the same.

## Documentation, questions and problems
- Everything about using Fooodie: [README of the main repository](https://github.com/bannanenbaer/fooodie#readme)
  ([App or integration?](https://github.com/bannanenbaer/fooodie#app-or-integration)).
- Questions, bugs and ideas: [issues of the main repository](https://github.com/bannanenbaer/fooodie/issues).
- Security problems: [security policy](https://github.com/bannanenbaer/fooodie/security/policy).

## Verifying a release
`fooodie.zip` of every release is the same file as in the release of the main repository, signed there with Sigstore
(`fooodie.zip.sigstore.json`, see the main repository's README).

## License
[AGPL-3.0-or-later](LICENSE) © bannanenbaer
