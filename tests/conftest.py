import os

# The desktop app is paused: its tests are left out of the default run.
# Set STAINLESS_CSM_DESKTOP_TESTS=1 to run them too.
if not os.environ.get("STAINLESS_CSM_DESKTOP_TESTS"):
    collect_ignore = ["test_ui_qt.py", "test_ui_plots.py"]

# Qt must not open a real display during tests, even where the session names one (wayland, xcb).
os.environ["QT_QPA_PLATFORM"] = "offscreen"
