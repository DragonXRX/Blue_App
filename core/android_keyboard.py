"""
Native Android Soft-Keyboard Height Detector using Pyjnius.
Listens to ViewTreeObserver.OnGlobalLayoutListener on the Android DecorView.
Accurately detects keyboard height in pixels across Android 7 to 14.
"""
from typing import Callable, Optional
from kivy.utils import platform

IS_ANDROID = (platform == "android")


class AndroidKeyboardListener:
    """Detects soft-keyboard height by observing changes in the Android Window visible frame."""
    def __init__(self, callback: Callable[[int], None]):
        self.callback = callback
        self._listener = None
        self._decor_view = None
        self._last_height = 0
        if IS_ANDROID:
            self._setup_listener()

    def _setup_listener(self):
        try:
            from jnius import autoclass, PythonJavaClass, java_method

            PythonActivity = autoclass("org.kivy.android.PythonActivity")
            Rect = autoclass("android.graphics.Rect")
            activity = PythonActivity.mActivity
            if not activity:
                return

            window = activity.getWindow()
            self._decor_view = window.getDecorView()
            root_view = self._decor_view.getRootView()

            class GlobalLayoutListener(PythonJavaClass):
                __javainterfaces__ = ["android/view/ViewTreeObserver$OnGlobalLayoutListener"]
                __javacontext__ = "app"

                def __init__(self, outer):
                    super().__init__()
                    self.outer = outer
                    self.rect = Rect()

                @java_method("()V")
                def onGlobalLayout(self):
                    try:
                        self.outer._decor_view.getWindowVisibleDisplayFrame(self.rect)
                        screen_height = self.outer._decor_view.getRootView().getHeight()
                        # Height difference between screen and visible display frame
                        key_height = screen_height - self.rect.bottom

                        # Only treat as soft keyboard if height is meaningful (> 100px)
                        if key_height > 100:
                            actual_height = key_height
                        else:
                            actual_height = 0

                        if actual_height != self.outer._last_height:
                            self.outer._last_height = actual_height
                            if self.outer.callback:
                                self.outer.callback(actual_height)
                    except Exception as ex:
                        print(f"[AndroidKeyboardListener] Error in layout callback: {ex}")

            self._listener = GlobalLayoutListener(self)
            self._decor_view.getViewTreeObserver().addOnGlobalLayoutListener(self._listener)
            print("[AndroidKeyboardListener] Successfully attached to ViewTreeObserver.")
        except Exception as e:
            print(f"[AndroidKeyboardListener] Failed to initialize native listener: {e}")
