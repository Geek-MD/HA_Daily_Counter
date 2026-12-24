[![Geek-MD - HA Daily Counter](https://img.shields.io/static/v1?label=Geek-MD&message=HA%20Daily%20Counter&color=blue&logo=github)](https://github.com/Geek-MD/HA_Daily_Counter)
[![Stars](https://img.shields.io/github/stars/Geek-MD/HA_Daily_Counter?style=social)](https://github.com/Geek-MD/HA_Daily_Counter)
[![Forks](https://img.shields.io/github/forks/Geek-MD/HA_Daily_Counter?style=social)](https://github.com/Geek-MD/HA_Daily_Counter)

[![GitHub Release](https://img.shields.io/github/release/Geek-MD/HA_Daily_Counter?include_prereleases&sort=semver&color=blue)](https://github.com/Geek-MD/HA_Daily_Counter/releases)
[![License](https://img.shields.io/badge/License-MIT-blue)](https://github.com/Geek-MD/HA_Daily_Counter/blob/main/LICENSE)

[![Ruff + Mypy + Hassfest](https://github.com/Geek-MD/HA_Daily_Counter/actions/workflows/validate.yaml/badge.svg)](https://github.com/Geek-MD/HA_Daily_Counter/actions/workflows/validate.yaml)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)
[![Checked with mypy](https://www.mypy-lang.org/static/mypy_badge.svg)](https://mypy-lang.org/)

<!-- ha-marketplace:exclude-start -->
[![Open your Home Assistant instance and open HA Daily Counter in the Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=Geek-MD&repository=HA_Daily_Counter&category=integration)
<!-- ha-marketplace:exclude-end -->

![](https://github.com/Geek-MD/HA_Daily_Counter/blob/main/custom_components/ha_daily_counter/brand/logo.png)

# HA Daily Counter

**Version 1.10.0** adds device event entities as counter triggers, including Ring motion and ding events. Restart Home Assistant after updating.

**HA Daily Counter** is a custom integration for Home Assistant that provides **automatically resettable counters** and optional **usage-time sensors**, perfect for tracking repetitive actions and how long equipment remains active. Now with **configurable reset cycles**, **multiple trigger support**, and **custom logic operators**.

---

## ✨ Features

- Create one or more counters with custom names.  
- Configure **one or more trigger entities** from multiple domains:
  - **Binary Sensors** (doors, windows, motion detectors)
  - **Sensors** (temperature, humidity, etc.)
  - **Switches, Lights, and Fans**
  - **Covers, Locks, and Alarm Control Panels**
  - **Automations** (track automation executions)
  - **Scripts** (monitor script runs)
  - **Input Helpers** (input_boolean, input_number, input_select)
- Choose the **trigger state** with Home Assistant's native **dynamic state selector**, linked to the entity selected in the preceding step. Custom and previously stored values remain supported.
- Define how multiple triggers are combined with **logic operators**:  
  - **AND** → All triggers must be active.  
  - **OR** → Any trigger increments the counter.  
- Filter entities by domain type for easy selection.
- **Auto-associate** the counter sensor with the trigger entity's device — the counter appears on the device's page in HA and automatically follows it if the source device is recreated after an integration reload failure. When monitoring **multiple entities** the counter is created as an independent virtual device so it is never duplicated across several device pages.
- Choose a reset cycle for each counter: every 15 minutes, hourly, daily, weekly, monthly, every two months, quarterly, yearly, or no automatic reset.
- Count either **all matching changes** or only a configurable maximum per reset cycle (default limit: `1`).
- Optionally classify the counter sensor, its Reset button, and its usage-time sensor as **Diagnostic** entities. Normal sensor classification remains the default.
- Optionally create a **usage-time sensor** that accumulates hours while the primary monitored entity remains in a selected state. Available states are discovered dynamically during configuration.
- Persistent values across Home Assistant restarts.  
- Fully manageable and reconfigurable via the UI (no YAML required). Existing counters can opt into the new per-cycle limit without being recreated.
- Renaming a counter entity in Home Assistant takes effect in place; integration services immediately follow its new entity ID.
- Exposed as `sensor` entities with `state_class: total_increasing`, the `events` unit and `mdi:counter` icon, so Home Assistant Recorder can generate long-term statistics.
- Includes **reset** and **set** services for manual control.
- Creates a **Reset** button entity for each counter, so manual cycles such as refilling a water softener can be restarted directly from the UI.
- **Multi-language Support**: English, Spanish, French, Portuguese, and German
- Native [**Probatio**](https://probatio.frenck.dev/) validation for configuration and options flows.

### Requirements

- Home Assistant **2026.9.0 or newer**. This integration uses the Probatio validation engine included with Home Assistant starting in 2026.9; see the [Home Assistant developer announcement](https://developers.home-assistant.io/blog/2026/09/30/probatio-validation-engine/).

---

## 🛠 Installation

<!-- ha-marketplace:exclude-start -->

### Option 1: Marketplace (Home Assistant 2026.11 or newer)

Marketplace is included with Home Assistant; no separate store installation or GitHub connection is required for this catalog integration.

1. Go to **Settings → Marketplace**.
2. Search for **HA Daily Counter** and open its repository page.
3. Select **Install**, review the version, and select **Install** again.
4. When installation finishes, complete the integration setup page that Home Assistant opens. If you close it, go to **Settings → Devices & services → Add integration → HA Daily Counter**.

Home Assistant will tell you through **Settings → System → Repairs** if a restart is required. A restart is no longer an unconditional installation step.

### Option 2: HACS (Home Assistant 2026.9–2026.10 only)

Marketplace replaced HACS in Home Assistant 2026.11. Use these legacy instructions only on an older supported Home Assistant release where HACS is already installed.

1. Open **HACS → Integrations**.
2. Search for **HA Daily Counter** and download it.
3. Restart Home Assistant.
4. Go to **Settings → Devices & services → Add integration → HA Daily Counter**.

### Option 3: Manual installation

1. Download the latest release from [GitHub](https://github.com/Geek-MD/HA_Daily_Counter/releases).  
2. Copy the `ha_daily_counter` folder into:  
   ```
   /config/custom_components/ha_daily_counter/
   ```
3. Restart Home Assistant.
4. Go to **Settings → Devices & services → Add integration → HA Daily Counter**.

<!-- ha-marketplace:exclude-end -->

---

## ⚙️ Configuration

1. Go to **Settings → Devices & Services → Add Integration → HA Daily Counter**.  
2. Fill in the multi-step form:  
   - **Step 1 – Counter Setup**:
     - **Name**: Friendly name of the counter.
     - **Entity Type**: Select the domain to filter entities (Binary Sensor, Sensor, Switch, Light, Fan, Cover, Lock, Alarm Control Panel, Automation, Script, or Input Helpers).
   - **Step 2 – Trigger Entity**:
     - **Trigger Entity**: Entity that will increment the counter (filtered to the selected type).
   - **Step 3 – Trigger State**:
     - **State to Monitor**: Home Assistant dynamically shows the states available for the entity selected in the preceding step. You can still enter a custom value when needed.
     - **Add Another Trigger?**: Toggle to add additional triggers. Subsequent entity selectors are automatically filtered to the **same domain** as the first entity.
   - **Step 4 – Reset Frequency**:
     - Choose when the counter returns to zero. Daily remains the default for backward compatibility.
     - Weekly cycles start on Monday. Monthly, bimonthly, quarterly, and yearly cycles start on the first day of their calendar period. All boundaries use Home Assistant's local timezone.
   - **Step 5 – Changes per Cycle**:
     - Choose **Count all changes** or **Count a limited number of changes**.
     - When limited counting is selected, set the maximum number of changes for each reset cycle. The default and minimum value is `1`.
   - **Step 6 – Additional Sensors and Classification**:
     - Enable **Classify entities as diagnostic** to move the counter and related entities to Home Assistant's Diagnostic section.
     - Enable **Create usage-time sensor** to add a duration sensor. This option is disabled by default.
   - **Step 7 – Usage State** *(shown only when usage-time tracking is enabled)*:
     - Select the state whose active duration should be accumulated. Home Assistant loads the choices dynamically from the first entity configured for the counter.

3. If multiple triggers are added:  
   - For each additional trigger, first select the entity, then select its state from the dropdown.
   - Configure the **logic operator** (AND/OR) when adding the second trigger.
   - The same logic applies to all subsequent triggers.  

### Count Ring motion and ding events

1. Add HA Daily Counter, or open an existing counter's **Configure** action.
2. Choose **Event (Ring motion / ding)** as the entity type.
3. Select the Ring device's motion or ding entity (`event.*`). Entity names depend on your device and language; select the entity directly, without a separate device dialog.
4. Under **State or event type**, select `motion` for movement or `ring` for a doorbell press (Ring's ding event uses the type `ring`). The list comes from the selected entity's supported event types. A custom type can be entered if the source is temporarily unavailable.
5. Set the reset cycle, optional counting limit, and diagnostic classification as usual.

Every new matching event increments the counter, including consecutive events of the same type. Attribute-only updates and restored timestamps do not count. The first update after a source was unavailable is ignored to avoid counting a restored event. Multiple event triggers use **OR**, and one source update increments at most once, even if triggers overlap. Events have no ongoing active state, so usage-time tracking is not offered for event counters. Existing state-based counters keep their AND/OR logic and usage-time options.

The same support works with other Home Assistant `event.*` entities. This feature listens to event entity updates; raw event-bus types such as `zha_event` are not configured here. Ring binary sensors, if present, can still be used through **Binary Sensor** and the `on` state.

### List and reconfigure existing counters

Open **Settings → Devices & Services → Integrations → HA Daily Counter**. The integration page groups the configured entries and provides access to their entities, including counter sensors, Reset buttons, and optional usage-time sensors. Open an entry's **Configure** (options) action to edit its counter. If an older entry contains several counters, the options flow first lets you select which counter to edit.

HA Daily Counter explicitly declares the `hub` integration type so Home Assistant includes it in the Integrations view. Its Helpers category describes its purpose and is separate from this integration type. After installing an update, restart Home Assistant so it reloads the manifest. Existing entries and entity IDs are retained; do not delete and recreate counters to apply this metadata change.

Version 1.9.1 was published with `integration_type: helper`. Home Assistant 2026.11.1 excludes that type from the Integrations view, even though its entities remain registered. Changing the manifest type to `hub` restores access to the integration page and its existing options flow after a restart.

To migrate an existing counter, open its **Configure** action. Complete the reconfiguration flow and select the desired mode under **Changes per Cycle**. Existing counters default to **Count all changes**, so upgrading does not change their behaviour until the user opts into a limit.

The same reconfiguration flow can enable or disable Diagnostic classification and usage-time tracking. Changing the usage entity or state starts a fresh duration measurement; disabling usage-time tracking removes the optional entity.

---

## 💡 Example Use Cases

- Count how many times the front door opened today.  
- Track how often lights were turned **on**.  
- Monitor motion detectors across multiple rooms, combined with **OR** logic.  
- Track automation executions (e.g., how many times "Turn on lights" automation ran).
- Monitor script runs (e.g., count "Night mode" script executions).
- Require two conditions (e.g., window open **AND** heater on) to increment.  
- Use multiple binary sensors to track activity across different zones.  
- Count washing-machine cycles between water-softener refills, using the counter's **Reset** button after each refill.

---

## 🖥 Services

Available services under the `ha_daily_counter` domain:

### 1. `ha_daily_counter.reset_counter`
Reset a counter to zero.

```yaml
service: ha_daily_counter.reset_counter
target:
  entity_id: sensor.my_counter
```

---

### 2. `ha_daily_counter.set_counter`
Set a counter to a specific integer value.

```yaml
service: ha_daily_counter.set_counter
data:
  entity_id: sensor.my_counter
  value: 42
```

---

## 📊 How It Works

- The counter increases by `+1` when its triggers match the configured states.  
- In limited mode, matching changes are ignored after the configured maximum is reached. Scheduled, button, and service resets start a new counting cycle.
- The optional usage-time sensor reports hours with duration and `total_increasing` metadata. It updates once per minute while active and shares the counter's scheduled and manual resets.
- Time accumulated before a Home Assistant restart is restored when it belongs to the current reset period. Time while Home Assistant is offline is not inferred.
- If multiple triggers are configured, the logic operator defines how they combine.  
- Counters reset to **0 at the configured period boundary** in Home Assistant's local timezone.
- Values persist across Home Assistant restarts.  

---

## 📜 License
MIT License. See [LICENSE](LICENSE) for details.  

---

## 🙏 Credits & Community

Thanks to the community members whose reports, feature ideas, and technical analysis have directly improved HA Daily Counter:

| Contribution | Contributor |
|---|---|
| Bug report: entity selection only showed binary sensors after choosing another domain ([#31](https://github.com/Geek-MD/HA_Daily_Counter/issues/31)) | [@ikswokinok](https://github.com/ikswokinok) |
| Feature request: attach a counter to the monitored entity's device ([#34](https://github.com/Geek-MD/HA_Daily_Counter/issues/34)) | [@alsmaison](https://github.com/alsmaison) |
| Feature request: configurable reset cycles instead of daily-only counters ([#43](https://github.com/Geek-MD/HA_Daily_Counter/issues/43)) | [@alsmaison](https://github.com/alsmaison) |
| Feature request: a Reset button for manually started cycles ([#44](https://github.com/Geek-MD/HA_Daily_Counter/issues/44)) | [@alsmaison](https://github.com/alsmaison) |
| Regression report: counters were no longer attached to the monitored device ([#46](https://github.com/Geek-MD/HA_Daily_Counter/issues/46)) | [@alsmaison](https://github.com/alsmaison) |
| Feature request: limit the number of counted events per reset cycle ([#48](https://github.com/Geek-MD/HA_Daily_Counter/issues/48)) | [@alsmaison](https://github.com/alsmaison) |
| Technical analysis and implementation guidance for Home Assistant's in-place entity ID lifecycle ([#50](https://github.com/Geek-MD/HA_Daily_Counter/issues/50)) | [@emontnemery](https://github.com/emontnemery) |
| Feature request: optional Diagnostic entity classification ([#52](https://github.com/Geek-MD/HA_Daily_Counter/issues/52)) | [@alsmaison](https://github.com/alsmaison) |
| Bug report: restore device attachment after the source device is recreated ([#53](https://github.com/Geek-MD/HA_Daily_Counter/issues/53)) | [@alsmaison](https://github.com/alsmaison) |
| Feature request: optional usage-time tracking alongside event counts ([#57](https://github.com/Geek-MD/HA_Daily_Counter/issues/57)) | [@alsmaison](https://github.com/alsmaison) |

---

<div align="center">
  
💻 **Proudly developed with GitHub Copilot and ChatGPT Codex** 🚀

</div>
