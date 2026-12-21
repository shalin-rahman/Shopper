# Record from the repo root with: vhs scripts/demo/demo.tape
# Needs python and the API requirements installed.
Output assets/demo.gif
Set FontSize 16
Set Width 1100
Set Height 520
Set Theme "Dracula"

Type "cd $(bash scripts/demo/setup.sh)" Enter
Sleep 1s
Type "python -m pytest -q tests/unit/test_host_tenant.py tests/unit/test_migration_036.py" Enter
Sleep 6s
