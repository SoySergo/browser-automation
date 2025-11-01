# Architecture Diagram - Task 2 Implementation

## System Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                         FastAPI Server                          │
│                      (app/main.py)                              │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                      API Routes                                 │
│                   (app/api/routes.py)                           │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                   Scenario Factory                              │
│                (Selects scenario based on service)              │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
         ┌───────────────────────────────────────┐
         │     IdealistaScenario Instance        │
         │   (app/scenarios/idealista.py)        │
         │   Inherits from BaseScenario          │
         └───────────────────┬───────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                      BaseScenario                               │
│                  (app/scenarios/base.py)                        │
│                                                                 │
│  ┌─────────────────────────────────────────────────────────┐  │
│  │  Infrastructure Methods:                                │  │
│  │  • _execute_action(name, func)                          │  │
│  │  • _wait(delay_type)                                    │  │
│  │  • _get_delay(delay_type)                               │  │
│  │  • cleanup()                                            │  │
│  └─────────────────────────────────────────────────────────┘  │
└──────┬────────────────────────┬───────────────────────┬─────────┘
       │                        │                       │
       ▼                        ▼                       ▼
┌──────────────┐    ┌──────────────────┐    ┌─────────────────┐
│  Settings    │    │ ScreenshotManager│    │ BrowserService  │
│ (config.py)  │    │ (screenshot_     │    │ (browser_       │
│              │    │  manager.py)     │    │  service.py)    │
└──────────────┘    └──────────────────┘    └─────────────────┘
```

## Component Interactions

### 1. Action Execution Flow (Debug Mode)

```
User Request → API → Scenario.execute()
                          ↓
                _execute_action("navigate_to_homepage", _navigate_to_homepage)
                          ↓
                ┌─────────────────────────────────────┐
                │ 1. Get action number (01)           │
                └─────────────────┬───────────────────┘
                                  ↓
                ┌─────────────────────────────────────┐
                │ 2. Screenshot BEFORE                │
                │    screenshot_manager.              │
                │    capture_before_action(           │
                │      page, "navigate_to_homepage", 1│
                │    )                                │
                │    → 01_before_navigate_to_         │
                │      homepage.png                   │
                └─────────────────┬───────────────────┘
                                  ↓
                ┌─────────────────────────────────────┐
                │ 3. Execute action                   │
                │    await _navigate_to_homepage()    │
                └─────────────────┬───────────────────┘
                                  ↓
                ┌─────────────────────────────────────┐
                │ 4. Screenshot AFTER                 │
                │    screenshot_manager.              │
                │    capture_after_action(            │
                │      page, "navigate_to_homepage", 1│
                │    )                                │
                │    → 01_after_navigate_to_          │
                │      homepage.png                   │
                └─────────────────┬───────────────────┘
                                  ↓
                          Return result
```

### 2. Delay/Timing Flow

```
Scenario calls: await self._wait("BETWEEN_ACTIONS")
                          ↓
                ┌─────────────────────────────────────┐
                │ BaseScenario._wait()                │
                │   • Check DEBUG_MODE                │
                │   • Select appropriate delay        │
                └─────────────────┬───────────────────┘
                                  ↓
                ┌─────────────────────────────────────┐
                │ BaseScenario._get_delay()           │
                │   if DEBUG_MODE:                    │
                │     return DEBUG_DELAY_BETWEEN_     │
                │            ACTIONS (5.0s)           │
                │   else:                             │
                │     return DELAY_BETWEEN_ACTIONS    │
                │            (1.5s)                   │
                └─────────────────┬───────────────────┘
                                  ↓
                ┌─────────────────────────────────────┐
                │ asyncio.sleep(delay)                │
                │   • 5.0s in debug mode              │
                │   • 1.5s in production mode         │
                └─────────────────────────────────────┘
```

## Clean Architecture Layers

```
┌──────────────────────────────────────────────────────────────┐
│                    Presentation Layer                        │
│  FastAPI endpoints, request/response models                  │
│  (app/api/, app/models/)                                     │
└──────────────────────────┬───────────────────────────────────┘
                           │
┌──────────────────────────┴───────────────────────────────────┐
│                     Business Logic Layer                     │
│  Scenario implementations (idealista.py)                     │
│  Pure business logic - no infrastructure concerns            │
└──────────────────────────┬───────────────────────────────────┘
                           │
┌──────────────────────────┴───────────────────────────────────┐
│                   Infrastructure Layer                       │
│  Base scenario (timing, screenshots)                         │
│  Browser service, screenshot manager                         │
│  (app/scenarios/base.py, app/utils/, app/services/)         │
└──────────────────────────┬───────────────────────────────────┘
                           │
┌──────────────────────────┴───────────────────────────────────┐
│                    Configuration Layer                       │
│  Settings, environment variables                             │
│  (app/config.py, .env)                                       │
└──────────────────────────────────────────────────────────────┘
```

## Mode Comparison

### Production Mode
```
┌────────────────────────────────────────────┐
│         Production Mode                    │
│                                            │
│  Browser: Headless ⚫                      │
│  Screenshots: Disabled ❌                  │
│  Delays: Realistic ⚡                      │
│                                            │
│  ┌──────────────────────────────────┐    │
│  │  1. Navigate (2.0s delay)        │    │
│  │  2. Accept cookies (1.5s delay)  │    │
│  │  3. Search (1.5s delay)          │    │
│  │  4. Click show all (1.5s delay)  │    │
│  │  5. View list (3.0s delay)       │    │
│  │  6. Open property (5.0s delay)   │    │
│  └──────────────────────────────────┘    │
│                                            │
│  Total time: ~14.5 seconds                │
└────────────────────────────────────────────┘
```

### Debug Mode
```
┌────────────────────────────────────────────┐
│          Debug Mode                        │
│                                            │
│  Browser: Visible 👁️                       │
│  Screenshots: Enabled 📸                   │
│  Delays: Extended 🐌                       │
│                                            │
│  ┌──────────────────────────────────┐    │
│  │  📸 01_before_navigate.png       │    │
│  │  1. Navigate (5.0s delay)        │    │
│  │  📸 01_after_navigate.png        │    │
│  │  📸 02_before_accept_cookies.png │    │
│  │  2. Accept cookies (5.0s delay)  │    │
│  │  📸 02_after_accept_cookies.png  │    │
│  │  📸 03_before_search.png         │    │
│  │  3. Search (5.0s delay)          │    │
│  │  📸 03_after_search.png          │    │
│  │  📸 04_before_click_show_all.png │    │
│  │  4. Click show all (5.0s delay)  │    │
│  │  📸 04_after_click_show_all.png  │    │
│  │  5. View list (10.0s delay)      │    │
│  │  📸 05_before_open_property.png  │    │
│  │  6. Open property (10.0s delay)  │    │
│  │  📸 05_after_open_property.png   │    │
│  └──────────────────────────────────┘    │
│                                            │
│  Total time: ~40 seconds                  │
│  Screenshots: 10 files                    │
└────────────────────────────────────────────┘
```

## File System Structure

```
browser/
├── app/
│   ├── scenarios/
│   │   ├── base.py                    ← Infrastructure base
│   │   ├── idealista.py               ← Business logic only
│   │   └── idealista_old.py           ← Backup
│   ├── services/
│   │   └── browser_service.py         ← Screenshot capability
│   ├── utils/
│   │   └── screenshot_manager.py      ← NEW: Screenshot logic
│   └── config.py                      ← Timing configuration
│
├── files/
│   └── debug/
│       └── screenshots/
│           ├── iteration_001/         ← Auto-created
│           │   ├── 01_before_*.png
│           │   ├── 01_after_*.png
│           │   └── ...
│           └── iteration_002/
│
├── docs/tasks/taks_2/
│   ├── task.md                        ← Original task
│   ├── IMPLEMENTATION.md              ← Detailed docs
│   └── SUMMARY.md                     ← Task completion
│
├── test_implementation.py             ← Configuration test
├── QUICK_REFERENCE.md                 ← Quick guide
└── README.md                          ← Updated main docs
```

## Key Design Decisions

### 1. Timing Abstraction
```python
# BAD (old way - hardcoded)
await asyncio.sleep(5)

# GOOD (new way - configurable)
await self._wait("BETWEEN_ACTIONS")
```

### 2. Screenshot Automation
```python
# BAD (manual screenshots everywhere)
if settings.DEBUG_MODE:
    await page.screenshot(path="01_before.png")
await some_action()
if settings.DEBUG_MODE:
    await page.screenshot(path="01_after.png")

# GOOD (automatic via wrapper)
await self._execute_action("some_action", self._some_action)
```

### 3. Configuration Centralization
```python
# BAD (scattered configuration)
delay = 5 if debug else 1.5

# GOOD (centralized in config.py)
delay = settings.DEBUG_DELAY_BETWEEN_ACTIONS
```

## Benefits Visualization

```
┌─────────────────────────────────────────────────────────┐
│                   BEFORE (Old Code)                     │
├─────────────────────────────────────────────────────────┤
│  • Hardcoded delays everywhere                          │
│  • No screenshot capability                             │
│  • Mixed infrastructure and business logic              │
│  • Difficult to modify timing                           │
│  • Difficult to add screenshots                         │
│  • Code duplication                                     │
└─────────────────────────────────────────────────────────┘
                         ↓ ↓ ↓
              REFACTORING WITH CLEAN ARCHITECTURE
                         ↓ ↓ ↓
┌─────────────────────────────────────────────────────────┐
│                    AFTER (New Code)                     │
├─────────────────────────────────────────────────────────┤
│  ✅ Centralized timing configuration                    │
│  ✅ Automatic screenshots in debug mode                 │
│  ✅ Separated concerns (business vs infrastructure)     │
│  ✅ Easy to modify (change config only)                 │
│  ✅ Easy to extend (inherit base class)                 │
│  ✅ No code duplication (DRY principle)                 │
│  ✅ Single switch for debug/prod (DEBUG_MODE)           │
└─────────────────────────────────────────────────────────┘
```
