# Quick Reference: Debug vs Production Mode

## Quick Start

### Production Mode (Fast, Headless, No Screenshots)
```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8030
```

### Debug Mode (Visible Browser, Screenshots, Extended Delays)
```bash
DEBUG_MODE=True uvicorn app.main:app --reload --host 0.0.0.0 --port 8030
```

## Key Differences

| Feature | Production | Debug |
|---------|-----------|-------|
| Browser Visibility | Headless | Headless |
| Screenshots | No | Yes (before/after each action) |
| Delays | Realistic (1.5-5s) | Extended (2.5-10s) |
| Log Level | INFO | DEBUG |
| Screenshot Location | N/A | `files/debug/screenshots/iteration_XXX/` |
| Use Case | Normal operation | Development, debugging, observation |

## File Structure

### Files Created by Implementation
```
app/
├── config.py                          # Updated with timing configs
├── scenarios/
│   ├── base.py                        # Updated with timing and screenshot support
│   └── idealista.py                   # Refactored to use base class utilities
├── services/
│   └── browser_service.py             # Added screenshot method
└── utils/
    └── screenshot_manager.py          # NEW: Screenshot management utility

files/
└── debug/
    └── screenshots/
        ├── iteration_001/             # Auto-created per run in debug mode
        │   ├── 01_before_navigate_to_homepage.png
        │   ├── 01_after_navigate_to_homepage.png
        │   ├── 02_before_accept_cookies.png
        │   ├── 02_after_accept_cookies.png
        │   └── ...
        └── iteration_002/

docs/tasks/taks_2/
├── task.md                            # Original task (Russian)
└── IMPLEMENTATION.md                  # Detailed implementation summary

test_implementation.py                 # Test script to verify config
.env.example                           # Updated with DEBUG_MODE documentation
README.md                              # Updated with new features
```

## Testing

### Run Configuration Test
```bash
# Production mode test
/home/sergio/Local_dev/python/browser/venv/bin/python test_implementation.py

# Debug mode test
DEBUG_MODE=True /home/sergio/Local_dev/python/browser/venv/bin/python test_implementation.py
```

## Architecture Highlights

### Clean Architecture Principles Applied

1. **Base Scenario Class** (`base.py`)
   - Provides timing utilities (`_wait`, `_get_delay`)
   - Provides action wrapper (`_execute_action`)
   - Handles screenshot initialization and cleanup
   - Single responsibility: scenario infrastructure

2. **Screenshot Manager** (`screenshot_manager.py`)
   - Separated concern: screenshot management
   - Automatic naming and numbering
   - Iteration directory management
   - Single responsibility: screenshot operations

3. **Configuration** (`config.py`)
   - All timing centralized
   - Mode-specific settings
   - Easy to extend with new delays

4. **Scenario Implementation** (`idealista.py`)
   - Uses base class utilities
   - No timing logic
   - No screenshot logic
   - Single responsibility: business logic

### Benefits
- Easy to add new scenarios (inherit from base)
- Easy to modify timing (change config)
- Easy to test (mock base class methods)
- No code duplication
- Clean separation of concerns

## Common Tasks

### Add New Action with Screenshots
```python
# In your scenario class (inherits BaseScenario)
await self._execute_action("my_action_name", self._my_action_method)
```

### Add Custom Delay
```python
# Use predefined delay types
await self._wait("BETWEEN_ACTIONS")

# Or use custom delay
await self._wait("BETWEEN_ACTIONS", custom_delay=3.0)
```

### Add New Delay Type
1. Add to `config.py`:
   ```python
   DELAY_MY_ACTION: float = 2.0
   DEBUG_DELAY_MY_ACTION: float = 6.0
   ```

2. Use in scenario:
   ```python
   await self._wait("MY_ACTION")
   ```

## Troubleshooting

### Screenshots not being created?
- Check `DEBUG_MODE=True` is set
- Check `files/debug/screenshots/` directory exists
- Look for logs: "Initialized screenshot directory"

### Browser still headless in debug mode?
- Ensure `DEBUG_MODE=True` is set before import
- Check config override in `config.py`
- Restart the server

### Delays not working?
- Check delay names match config (e.g., "BETWEEN_ACTIONS")
- Verify config.py has both prod and debug versions
- Check logs for delay messages

## Next Steps

1. Run production mode for normal operation
2. Use debug mode when:
   - Developing new scenarios
   - Debugging issues
   - Observing browser behavior
   - Creating documentation screenshots

3. Screenshots will help with:
   - Understanding flow issues
   - Debugging selectors
   - Documenting behavior
   - Training new developers
