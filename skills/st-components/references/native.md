# Apply Streamlit guidance through st-components

For work touching Streamlit, use developing-with-streamlit with the target project's interpreter. Its discovery script locates the installed Streamlit skill. Follow its current topic table. If unavailable, inspect the installed streamlit/.agents/skills/developing-with-streamlit directory and native signatures. The library checkout defines the wrapper API. Check both layers.

| Native guidance | Framework application |
|---|---|
| session-state, multipage-apps | Use component state, refs, scoped context or shared state. Keep generated widget identities under framework control. Use Router, Page and chrome. |
| layouts, selection-widgets, data-display | Choose the corresponding elements. Width stretch/content replaces new use_container_width usage. Native containers may compute hidden content. Gate costly work inside a mounted child when needed. Inspect handle availability before copying a native context-manager example. |
| performance | Cache expensive pure loads with suitable invalidation. Apply cheap view filters afterwards. Consider App.cache_data vs App.cache_resource. Include access boundaries in cache keys. Avoid caching renders or user-specific mutable sessions in global resources. Scoped fragments and forms address different causes of reruns. |
| theme, design, accessibility | Use real labels, alt where supported, clear titles, visible errors, focus indicators, non-color status cues and readable contrast in both modes. Keep keyboard behavior. |
| custom-components-v2, third-party-components | Look for a native command and its wrapper first. Use the recommended public component API for new frontend interactions. Maintain an existing v1 bridge in scope when applicable. Test real events and theme changes in the browser. |
| testing, agent-api | Follow the project's test setup. Combine deterministic tests and real interactions where necessary. Use isolated data for side effects. |

## Styling

Examples 05 and 15 show two levels. Inspect `App._load_theme_from_config` when an edit seems ignored. The framework prefers .streamlit/stc-config.toml with its app theme over the flat .streamlit/config.toml fallback. Distinguish runtime changes from save_theme/save_config, which write files. Use native theme and layout options first.

For requested per-instance CSS inspect the element's `_slots` and `_default_slot` before using `style=`. A property applies to the default slot. A named slot targets its declared node. An & selector targets the scoped wrapper. Prefer declared slots over fragile DOM selectors. Style introduces a keyed container and can affect layout. An iframe needs its own theme integration. Use the theme provided to the frontend, including CSS variables the component library injects. Verify hover, selection, focus and alerts together in light and dark modes.

## Extending the API

1. Inspect `st_components/elements/__init__.py`, the family module, factory and prop_types, example 06 and test_streamlit_contract.py. Compare the native signature, behavior and defaults in supported versions. Check pyproject.toml and CI. A native parameter may be reserved or handled differently by the framework.
2. Compose existing elements for reusable Python UI. For a simple callable inspect `element_factory` in st_components.elements.factory. Configure child_prop, callback_prop, default_prop, has_key and slots as appropriate. For special output, containers or event payloads implement an Element. Application-specific widgets can stay in their app.
3. In Element.render call the bridge, using widget_key() for keyed widgets, widget_child for a positional argument, widget_callback for event adaptation and widget_props or self._st_props for remaining kwargs. Exclude already consumed props. Never forward framework-only key/children/ref/style. Set _default_output_prop or override get_output(raw) to handle missing state precisely. Inspect render_handle when bridging child containers.
4. For newer optional keywords, omit unset arguments on earlier supported Streamlit versions using optional_props where appropriate. Preserve explicit False, zero and empty values. Test signatures and rendered kwargs, native integration, exports, docs and relevant gallery entries. Test special layout children inside their parent.

Keep extensions aligned with the standard library's scope. Do not remove supported options solely because new application code should favor another spelling.
