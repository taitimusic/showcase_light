from typing import Optional


class ContextManager:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._current_site_id = None
            cls._instance._observers = []
        return cls._instance

    @property
    def current_site_id(self) -> Optional[int]:
        return self._current_site_id

    def set_current_site(self, site_id: Optional[int]) -> None:
        self._current_site_id = site_id
        for observer in self._observers:
            observer.on_site_changed(site_id)

    def register_observer(self, observer) -> None:
        if observer not in self._observers:
            self._observers.append(observer)
