# 🤖 Let AI Do the Maintenance: Automated Home Assistant Updates with OpenAI

**How I turned an OpenAI-powered Home Assistant conversation agent into a nightly maintenance assistant, with real update reports and a repair-based restart.**

*HA Lab Notes · Tomáš Brudný · December 2026*

![A cartoon of a hobbyist sleeping while a robot technician monitors Home Assistant at 02:00](images/night-shift-ai-illustration.jpg)

*Concept illustration, AI-generated for this article. The interface excerpts below are faithful English translations of genuine Home Assistant captures from the experiment; they are marked as translations. The original repair-issue screenshot is already in English.*

Why spend every evening clicking through available updates? I wanted Home Assistant to check its software, install updates according to my chosen policy, tell me what actually happened, and restart when required. An AI agent can make the report much more useful than a generic "update available" notification.

This article explains how I achieved that in a real installation. It also explains the problems that appeared along the way: inaccurate update counts, authorization failure in scheduled automations, unsupported backup parameters, and a missing restart.

> **Read this first:** Automatic upgrades can interrupt a smart home, cause compatibility problems, and break critical integrations. A language model can misinterpret instructions or report incorrect results. The lab's fully autonomous policy intentionally allowed prereleases and updates without a verified backup. I do not recommend that as the default. Start in audit-only mode, retain recoverable off-device backups, and use a test instance or a planned maintenance window before enabling installation. Do not depend on Home Assistant alone for life-safety or security functions.

## 1. What you need

| Requirement | Why |
|---|---|
| Home Assistant installation with update entities | The platform that owns the state and performs updates |
| OpenAI integration (built into HA) | Conversation agent and language model |
| Home Assistant AI tools (built-in tool set) | Access to administrative actions and live data, where supported |
| A dedicated maintenance conversation agent | Separate from ordinary voice commands |
| OpenAI API account and paid API credit | Model requests are billed separately |
| Home Assistant Companion App | Receives maintenance reports |
| YAML access (e.g. File Editor app on HA OS, or another editor) | Adds the local REST command and automation |

**Tested environment:** Home Assistant Core 2026.12.3, HA OS 18.4, Supervisor 2026.12.4 around the project's development. The HA integration screen initially showed the model `gpt-6-luna`; select an available model in your own account that supports the Home Assistant tools. No local Ollama installation was needed, and no separate MCP server is necessary for the native HA conversation agent's built-in tools. Existing third-party tool sets depend on your integrations.

![Workflow: time trigger to local REST call, conversation agent, HA tools, reports and Repairs](images/architecture.svg)

## 2. 💳 Set up OpenAI API billing and a key

A ChatGPT Plus subscription does not automatically pay for OpenAI API calls. The API has its own organization, projects, keys and billing. The current minimum initial prepaid purchase is **US$5**; US$10 is the usual default choice in the payment screen. This is credit to consume as needed, not a mandatory monthly subscription.

### Step by step

1. Open [OpenAI Platform](https://platform.openai.com/) and sign in or create an API account.
2. Open [API billing overview](https://platform.openai.com/settings/organization/billing/overview). Select the organization you intend to use.
3. Add a payment method, choose an initial credit purchase (for example **$5**) and review the amount due.
4. Decide whether automatic reload should be active. For a first experiment I would turn it off, so the credit purchase is one-time. If you enable reload, choose sensible limits.
5. Confirm the purchase yourself and allow the balance time to update.
6. In the API platform create a separate project for Home Assistant if desired, then open [API keys](https://platform.openai.com/api-keys). Create a key for the project, copy it once and store it securely.
7. Monitor costs in [API usage](https://platform.openai.com/usage). Review [API pricing](https://openai.com/api/pricing/) for your model. Where available, set enforced spending limits; a monthly recharge limit is not itself a usage cap.

Typical purchased credits expire after one year; regional terms can differ. The exact cost depends on model choice, number of requests, input/output token usage and any applicable feature charges. See the [official prepaid billing guide](https://help.openai.com/en/articles/8264644-setting-up-and-managing-prepaid-api-billing) and [separate API billing explanation](https://help.openai.com/en/articles/9039756-managing-billing-for-chatgpt-and-the-api-platform).

### How long could $5 last?

A useful real-world point of reference: during **21–27 December 2026**, the lab's API usage dashboard showed only **$0.16** in total recorded API costs over seven calendar days. This was overall API usage, **not an isolated maintenance-only measurement**.

| Calculation | Estimate at that observed rate |
|---|---:|
| Average daily cost | $0.023 |
| Average 30-day cost | $0.69 |
| $5 of credit | About 219 days / 7.3 months |

This is an extrapolation, not a guarantee or a fixed OpenAI tariff. A day with many updates, additional agent tools, other automations, voice requests or a more expensive model may cost substantially more. Your own usage dashboard is the best way to estimate the run cost. Remember the credit expiry.

**Never publish an OpenAI API key in GitHub or in a Home Assistant screenshot.** API keys and Home Assistant access tokens are two separate credentials.

## 3. Install and configure the OpenAI integration

1. Open **Settings → Devices & services → Add integration** in Home Assistant.
2. Find **OpenAI** and follow the setup dialog. Enter your OpenAI API key in the integration's private credential field.
3. Open the integration page and select **Add conversation agent**. Choose a convenient name, such as **HA Maintenance**.
4. In the agent configuration, select a compatible model and add your maintenance instructions.
5. Select the **Home Assistant** tool set if your HA version supports it. Administrative tools are powerful and require appropriate access. This is different from the Device control tool set for ordinary lights and switches.
6. Save and find the actual conversation entity ID. My lab agent was named `conversation.ha_maintenance`.

![Actual integration screen with the Add conversation agent button](images/openai-add-agent.svg)

*English translation of the actual lab integration screen, showing “Add conversation agent”.*

![Initial setup of the Home Assistant AI tool set](images/initial-ai-tool-options.svg)

*English translation of the actual initial setup. The Home Assistant tool set is checked. In later testing I kept my four existing tool sets enabled (Home Assistant, Device control, ESPHome Device Builder and Music Assistant). That was the lab's configuration, not a requirement. For a new maintenance agent, start with the minimum needed privileges and avoid exposing unrelated tools.*

A dedicated maintenance agent helps separate administrative requests from everyday household control. Do not expose it to untrusted voice users or remote callers. Prompt instructions are not a security boundary: configure the permissions of any enabled tools accordingly.

📖 [OpenAI Home Assistant integration](https://www.home-assistant.io/integrations/openai_conversation/) · [Home Assistant AI tools](https://www.home-assistant.io/integrations/llm/)

## 4. 🧠 Give the agent real data, not just instructions

An early experiment exposed a serious problem: the agent reported no available updates while Home Assistant's update page clearly showed multiple items. A list of entity names alone is not proof of their current state.

Home Assistant supports Jinja in the conversation agent's instructions. We used it to include the actual update entity data before the model responds.

```jinja
{% set updates = states.update | list %}
{% set available = updates | selectattr('state', 'eq', 'on') | list %}
{% set unverified = updates | rejectattr('state', 'in', ['on', 'off']) | list %}
Available updates: {{ available | count }}
Unverified update states: {{ unverified | count }}

{% for s in available %}
- {{ s.name }} ({{ s.entity_id }})
  Installed: {{ s.attributes.get('installed_version', 'unknown') }}
  Latest: {{ s.attributes.get('latest_version', 'unknown') }}
  In progress: {{ s.attributes.get('in_progress', false) }}
{% endfor %}
```

| State | Interpretation |
|---|---|
| `on` | An update is offered |
| `off` | No update is currently offered, which may include a skipped version |
| `unknown` / `unavailable` | Status cannot be verified |

Paste the complete [English agent instructions](examples/agent-instructions-en.txt) into the conversation agent. These are an anonymized adaptation of the lab instructions with a safer audit/backup-first default and an explicitly opt-in lab mode.

The model must re-read live state after any installation. An instruction to check the system is not permission to install updates. A result returned by an action is not proof that the installation finished.

### First manual test

Open **Developer Tools → Actions** and select `conversation.process`. Choose the maintenance agent and ask it to list all available updates, without installing anything. Compare the output with **Settings → System → Updates**.

For a separate manual installation test, confirm that the agent can discover `update.install` with `homeassistant__search_actions`, and can execute a deliberately selected test update with `homeassistant__call_action`. In the lab we selected Matter Server and requested verification of the new version.

![Actual Assist exchange reporting a Matter Server upgrade](images/manual-matter-update-report.svg)

*English translation of the actual Assist conversation: the agent reported Matter Server 9.3.0 → 9.4.0 and said the update was no longer offered. A subsequent live state check is the standard for verification.*

## 5. 🔑 Why the scheduled automation needed REST authentication

The direct `conversation.process` test worked manually, but our system-triggered automation encountered `Unauthorized` with the administrative tool calls. The key distinction is the identity of the caller: a scheduled automation does not necessarily carry an authenticated administrator's user context.

Instead of weakening authorization or creating another agent, we used Home Assistant's authenticated **local Conversation REST API** with a valid long-lived access token belonging to an authorized user. This gives the request a legitimate user context. It does not bypass permission checks.

There were two separate authentication problems during development:

- The OpenAI API key authenticates model requests to OpenAI.
- The Home Assistant long-lived token authenticates our local REST request. An HTTP 401 on this local request means the token or request authorization must be checked before blaming the model.

### Generate the Home Assistant token

1. In Home Assistant, open your account profile and find **Security → Long-lived access tokens**.
2. Create a token with a descriptive name. Use an account authorized for the exact administrative operations you intend to permit; restrict access as far as the platform allows.
3. Copy the token privately once. Never expose it in the conversation agent's prompt.
4. Add the URL and the full `Bearer` header to your private `secrets.yaml`. Choose a locally reachable URL with secure transport where applicable; never expose the administrative API publicly.

Example only (replace both placeholders privately):

```yaml
ha_maintenance_url: "https://homeassistant.example.invalid/api/conversation/process"
ha_maintenance_token: "Bearer REPLACE_WITH_YOUR_HOME_ASSISTANT_LONG_LIVED_ACCESS_TOKEN"
```

The example domain is intentionally non-functional. Use your own trusted HA endpoint. If using loopback, verify that it reaches HA Core in your installation. Never put a real address, key or token into the repository.

## 6. Configure the local REST command

Merge the following into `configuration.yaml` (do not duplicate the top-level `rest_command` section):

```yaml
rest_command:
  ha_maintenance_ai:
    url: !secret ha_maintenance_url
    method: POST
    headers:
      Authorization: !secret ha_maintenance_token
      Content-Type: "application/json"
    payload: >-
      {
        "agent_id": "conversation.ha_maintenance",
        "language": "en",
        "text": {{ maintenance_request | default("Check all Home Assistant updates and report. Do not install or change anything.") | to_json }}
      }
    timeout: 600
```

The actual lab command included a fixed installation request in Czech and a 600-second timeout. This public version allows the automation to pass an explicit request and defaults to checking only. Change `agent_id` for your setup; the API supports a target agent ID and returns a structured conversation response.

1. Save your changes.
2. Check Home Assistant configuration and reload the REST command integration if supported, otherwise restart HA at a suitable time.
3. Use **Developer Tools → Actions** to run `rest_command.ha_maintenance_ai` manually with the read-only request.
4. Check the HTTP response and the returned report. Test notifications separately.

The REST API returns an HTTP status, content and headers. An HTTP 200 confirms the request succeeded at the transport/application level; it does not prove that every requested update succeeded.

📖 [Conversation API](https://developers.home-assistant.io/docs/intent_conversation_api/) · [REST command integration](https://www.home-assistant.io/integrations/rest_command/) · [Secrets](https://www.home-assistant.io/docs/configuration/secrets/)

## 7. ⏰ Schedule it for 02:00 and send a report

Create a new Home Assistant automation under **Settings → Automations & scenes**, open the YAML editor and use [the audit-only automation](examples/automation-audit-only.yaml) first. It invokes the same agent every night at 02:00 and extracts the human-readable response from `maintenance_report.content.response.speech.plain.speech`.

Replace the example notification action with the actual action created by your Home Assistant Companion App. Test it using Developer Tools. The REST response text is not an authoritative update state; missing information must be reported as unknown rather than success.

When you have independently tested the workflow, decide which updates the agent may install. I recommend a supported stable-update allowlist, current backups saved away from the host, a maintenance window and an explicit review process for Core/OS/Supervisor, prereleases and anything critical.

### The fully automatic lab variant

In my own experiment I chose a more autonomous policy, including available prereleases and continuing if a backup was unavailable. The lab preferred a single agent. The [lab installation automation](examples/automation-lab-install.yaml) reproduces the workflow in English with placeholders, plus additional conservative checks before restarting.

**This example is intentionally separate from the safer audit configuration.** It is a high-risk opt-in option for a controlled lab, not a recommended unattended production setup. It requires explicitly electing that policy, verifying the scope, and having a recovery plan. Do not enable both example automations at the same time.

## 8. 🛠️ Troubleshooting: what really happened

### An unsupported backup option

The agent initially attempted an update using `backup: true`, but a particular update entity did not support it. Home Assistant's optional backup argument is not the same as a complete system backup. It is supported only by compatible update entities.

Use [`update.install`](https://www.home-assistant.io/actions/update.install/) on only the intended entity. If a backup or version argument fails, inspect whether the installation is already in progress before any retry. The safer choice is to skip installation if a suitable backup is not verified. Do not repeat commands without knowing their actual effects.

### The model's summary is not a restart signal

The initial automation checked whether its response included the exact line `RESTART_CORE: ANO`. Two updates succeeded, but the model did not include that marker even though Home Assistant's Repairs page requested a restart. The restart branch was skipped.

There was also a separate overnight run in which a tool returned success but the model failed to produce a valid final response. This is why a language model should not be the only source of restart decisions.

Our fix was to inspect Home Assistant's **actual repair issues** using a template rather than relying on the wording of the agent's report.

Open **Developer Tools → Template** and run:

```jinja
{% for i in issues().values() %}
  {{ i.domain }}: {{ i.issue_id }}
{% endfor %}
```

![Three matching marketplace restart requests in the lab](images/restart-required-repairs.jpg)

*Real screenshot cropped to the three restart-related issues. The IDs are from the marketplace integration. Other repair issues must not trigger a restart.*

This is the condition that worked in the lab:

```jinja
{{ issues().values()
   | selectattr('domain', 'eq', 'marketplace')
   | selectattr('issue_id', 'match', '^restart_required_')
   | list | count > 0 }}
```

The automation sends a warning, waits 30 seconds, and calls `homeassistant.restart` only when the matching repair exists. The owner reported that the modified automation worked during the manual test. The additional checks in the public example require HTTP success and recheck the issue and known update-in-progress states before restarting; those hardening changes are not independently validated on the lab installation.

**Limitations:** The particular domain and prefix are version/integration-specific. Inspect your own Repairs output; this is not a universal restart detector. A restart can disrupt Home Assistant, a REST response or notifications. If the response is missing, malformed, times out or the system restarts during the request, inspect the automation trace and actual states manually. Do not schedule aggressive blind retries. The example is not a guarantee of post-restart recovery or a complete transaction.

📖 [Home Assistant Repairs template function](https://www.home-assistant.io/template-functions/issues/)

## 9. ✅ Real lab result

The December 27 trace returned two successful updates according to the agent's report. The following excerpts are English translations of the original Czech trace:

| Component | Before | After | Reported result |
|---|---:|---:|---|
| Tessera Screen Manager | 0.4.132 | 0.4.133 | Success; update state off |
| Oral-B Live | v0.10.0 | v0.11.0 | Success; update state off |

![Actual update trace, two reported successful updates and their installed versions](images/update-report-two-successes.svg)

![Actual report counters](images/update-report-counts.svg)

The report also disclosed unavailable remote update entities and unverified states. It did not check every remote component or install every available ESPHome firmware. That distinction matters: a successful local update run does not mean every system everywhere is up to date.

The manual restart test following the repair-based change was confirmed by the owner. The scheduled 02:00 automation was configured; ongoing long-term reliability and independent health checks after restart remain to be tested.

## 10. Checklist before enabling an automatic installation

- [ ] Backup and restore tested; off-device copy available.
- [ ] OpenAI API key and local HA token stored privately, with appropriate permissions.
- [ ] A dedicated agent works in **read-only** mode and matches actual update states.
- [ ] The chosen update entity supports the intended action.
- [ ] Notification action works on your own phone.
- [ ] Manual safe test update verified using new actual states.
- [ ] The maintenance window does not interrupt critical activities.
- [ ] Only intended repairs trigger restart, and a known in-progress update blocks it.
- [ ] A separate post-restart check or manual recovery procedure exists.
- [ ] API usage reviewed and spending controls configured.

## 11. 👍 What I learned

The most useful combination was not asking the AI to do everything on faith. Home Assistant calculates real state with templates, uses its authorized tools to carry out actions, and evaluates its Repairs directly; AI helps explain the results and operates within the selected policy.

It took several attempts to get this working. The difficult parts were authentication, verifying updates and the restart condition, not writing the time trigger. Once those were understood, the solution became much clearer.

If you try this experiment, share what works on your version and which update entities you can manage. A GitHub ⭐ is appreciated!

## Files

- [English agent instructions](examples/agent-instructions-en.txt)
- [Private secrets template (placeholders only)](examples/secrets.yaml.example)
- [REST command configuration fragment](examples/configuration.fragment.yaml)
- [Audit-only daily automation](examples/automation-audit-only.yaml)
- [Optional high-risk lab installation automation](examples/automation-lab-install.yaml)
- [Repairs template](examples/repairs-check.jinja)

These files are illustrative, translated/anonymized examples. Merge them into your own configuration, substitute your local entity IDs and verify them in HA before enabling any write action. No actual Home Assistant tokens, Wi-Fi credentials, OpenAI keys, addresses or private entity names are included.

## Further reading

- [Home Assistant OpenAI integration](https://www.home-assistant.io/integrations/openai_conversation/)
- [Home Assistant AI tool sets](https://www.home-assistant.io/integrations/llm/)
- [Update entities](https://www.home-assistant.io/integrations/update/)
- [Updating with update.install](https://www.home-assistant.io/actions/update.install/)
- [Home Assistant backups](https://www.home-assistant.io/common-tasks/general/#backups)
- [OpenAI API prepaid billing](https://help.openai.com/en/articles/8264644-setting-up-and-managing-prepaid-api-billing)
- [OpenAI API key security](https://help.openai.com/en/articles/5112595-best-practices-for-api-key-safety)

*Lab screenshots: actual Home Assistant installation, with English reconstructions of the original Czech interface excerpts clearly labelled as translations. The repair-issue crop is an original screenshot. Illustration: AI-generated conceptual artwork. All examples exclude credentials and private network details.*
