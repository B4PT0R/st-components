"""
Typed query parameter management via modict.

Wraps ``st.query_params`` with a modict schema so that URL parameters
are coerced to the declared types on read and serialized on write.

::

    class PageParams(QueryParams):
        page: str = "home"
        tab: str = "overview"
        debug: bool = False

    params = App(query_params=PageParams).params
    params.page          # "dashboard" (from URL, coerced to str)
    params.debug         # True (from "true" in URL, coerced to bool)
    params.tab = "settings"  # updates URL immediately
"""
import streamlit as st
from modict import modict


class QueryParams(modict):
    """Base class for typed query parameter schemas.

    Subclass to declare expected parameters with types and defaults::

        class MyParams(QueryParams):
            page: str = "home"
            sort: str = "date"
            limit: int = 20
            desc: bool = True
    """
    _config = modict.config(default_required="never")


class _QueryParamsProxy:
    """Live proxy that syncs a modict schema with ``st.query_params``."""

    def __init__(self, schema_cls):
        object.__setattr__(self, "_cls", schema_cls)
        object.__setattr__(self, "_instance", None)

    def _sync(self):
        """Read current URL params and merge into a fresh schema instance."""
        instance = self._cls()
        raw = st.query_params.to_dict()
        for key, value in raw.items():
            try:
                instance[key] = value
            except (TypeError, ValueError, KeyError):
                pass  # unknown key or wrong type — skip

        object.__setattr__(self, "_instance", instance)
        return instance

    def _get(self):
        return self._instance if self._instance is not None else self._sync()

    def __getattr__(self, name):
        return getattr(self._get(), name)

    def __setattr__(self, name, value):
        self[name] = value

    def __getitem__(self, key):
        return self._get()[key]

    def __setitem__(self, key, value):
        self._write({key: value})

    def __contains__(self, key):
        return key in self._get()

    def __repr__(self):
        return f"QueryParams({dict(self._get())})"

    def update(self, **kwargs):
        """Update multiple params at once."""
        self._write(kwargs)

    def _write(self, changes):
        candidate = self._get().copy()
        for key, value in changes.items():
            candidate[key] = value
        # Commit the local view only after validation and the URL write succeed.
        st.query_params.update({key: candidate[key] for key in changes})
        object.__setattr__(self, "_instance", candidate)

    def clear(self):
        """Reset to schema defaults and clear URL params."""
        st.query_params.clear()
        object.__setattr__(self, "_instance", None)

    def to_dict(self):
        """Return a plain dict of current values."""
        return dict(self._get())


def query_params(schema=None):
    """Create a typed query params proxy.

    Args:
        schema: A :class:`QueryParams` subclass. If ``None``, uses a
                plain ``QueryParams`` (accepts any key).

    ::

        class PageParams(QueryParams):
            page: str = "home"
            tab: str = "overview"

        params = query_params(PageParams)
        params.page       # from URL or default
        params.tab = "x"  # updates URL
    """
    cls = schema or QueryParams
    return _QueryParamsProxy(cls)
