"""State persistence mixin for MultiWindowGUI.

Handles saving/restoring window geometry, column widths, fonts,
and tab group state to/from gui_config.json.
"""

import importlib

from PyQt6.QtWidgets import QApplication


class StatePersistenceMixin:
    """Mixin providing layout save/restore and config reload.

    Expects the host class to have:
        - self.config_manager: GUIConfigManager
        - self._window_registry: dict
        - self._get_live_group(), self._group_windows() (from WindowManagerMixin)
        - All sub-window attributes
    """

    # --- Save ---

    def _on_save_layout(self) -> None:
        self._save_all_window_states()
        self._save_column_widths()
        self.config_manager.save()
        self._log_window_event("Layout saved (gui_config.json)")

    def _assign_table_window_keys(self) -> None:
        """Stamp each table widget with its gui_config.json window_key so the
        column-style popover knows where to persist width/decimal overrides.
        Call once after sub-windows are created, before any user interaction.
        """
        mapping = [
            (self.base_price_window, "base_price"),
            (self.instruments_info_window, "option_trading"),
            (self.risk_window, "risk"),
            (self.fitted_vol_window, "vol_params"),
            (self.fair_vol_window, "vol_params"),
            (self.execution_window, "execution"),
            (self.trade_window, "trade"),
            (self.market_trade_window, "trade"),
            (self.executor_request_window, "executor_request"),
        ]
        for window, key in mapping:
            try:
                table = (window.get_table_widget()
                         if hasattr(window, 'get_table_widget')
                         else window.table_widget)
                table.window_key = key
            except (AttributeError, NotImplementedError):
                pass

        # Parameter windows have multiple tables with different keys
        try:
            self.parameter_window.table_widget.window_key = "parameter_vol_retreat"
            self.parameter_window.other_retreat_table.window_key = "parameter_other_retreat"
            self.width_parameter_window.table_widget.window_key = "parameter_width"
        except AttributeError:
            pass

    def _save_column_widths(self) -> None:
        data = self.config_manager.data
        if "columns" not in data:
            data["columns"] = {}

        window_key_map = [
            (self.base_price_window, "base_price"),
            (self.instruments_info_window, "option_trading"),
            (self.risk_window, "risk"),
            (self.fitted_vol_window, "vol_params"),
            (self.execution_window, "execution"),
            (self.trade_window, "trade"),
            (self.market_trade_window, "trade"),
        ]

        for window, key in window_key_map:
            try:
                table = (window.get_table_widget()
                         if hasattr(window, 'get_table_widget')
                         else window.table_widget)
                widths = table.save_column_widths_by_name()
                if key not in data["columns"]:
                    data["columns"][key] = {}
                for col_name, width in widths.items():
                    if col_name not in data["columns"][key]:
                        data["columns"][key][col_name] = {}
                    data["columns"][key][col_name]["width"] = width
            except Exception as e:
                print(f"Save column widths for {key}: {e}")

        try:
            for table, key in [
                (self.parameter_window.table_widget, "parameter_vol_retreat"),
                (self.parameter_window.other_retreat_table, "parameter_other_retreat"),
                (self.width_parameter_window.table_widget, "parameter_width"),
            ]:
                widths = table.save_column_widths_by_name()
                if key not in data["columns"]:
                    data["columns"][key] = {}
                for col_name, width in widths.items():
                    if col_name not in data["columns"][key]:
                        data["columns"][key][col_name] = {}
                    data["columns"][key][col_name]["width"] = width
        except Exception as e:
            print(f"Save column widths for parameter tables: {e}")

    def _save_all_window_states(self) -> None:
        for name, entry in self._window_registry.items():
            if hasattr(entry["window"], "save_state"):
                self.config_manager.set_window_state(
                    name, entry["window"].save_state()
                )

        tab_groups: list[dict] = []
        seen_groups: set[int] = set()
        for name, entry in self._window_registry.items():
            group = self._get_live_group(entry["window"])
            if group and id(group) not in seen_groups:
                seen_groups.add(id(group))
                tab_groups.append(group.save_group_state())

        geo = self.geometry()
        self.config_manager.set_main_window_state({
            "geometry": {
                "x": geo.x(), "y": geo.y(),
                "width": geo.width(), "height": geo.height(),
            },
            "tab_groups": tab_groups,
        })

    # --- Restore ---

    def _restore_all_window_states(self) -> None:
        for name, entry in self._window_registry.items():
            state = self.config_manager.get_window_state(name)
            if state and hasattr(entry["window"], "restore_state"):
                entry["window"].restore_state(state)
        main_state = self.config_manager.get_main_window_state()
        if main_state and "geometry" in main_state:
            g = main_state["geometry"]
            self.setGeometry(g["x"], g["y"], g["width"], g["height"])

        if main_state and "tab_groups" in main_state:
            for group_state in main_state["tab_groups"]:
                tab_names = group_state.get("tabs", [])
                valid_names = [n for n in tab_names if n in self._window_registry]
                if len(valid_names) < 2:
                    continue
                self._group_windows(valid_names[0], valid_names[1])
                if len(valid_names) > 2:
                    group = self._get_live_group(
                        self._window_registry[valid_names[0]]["window"]
                    )
                    if group:
                        for extra_name in valid_names[2:]:
                            win = self._window_registry[extra_name]["window"]
                            win.hide()
                            group.add_tab(win, extra_name)
                            win._tab_group = group
                if "geometry" in group_state:
                    group = self._get_live_group(
                        self._window_registry[valid_names[0]]["window"]
                    )
                    if group:
                        g = group_state["geometry"]
                        group.setGeometry(g["x"], g["y"], g["width"], g["height"])
                if "active_tab" in group_state:
                    group = self._get_live_group(
                        self._window_registry[valid_names[0]]["window"]
                    )
                    if group:
                        group._tab_widget.setCurrentIndex(group_state["active_tab"])

    # --- Reload ---

    _WINDOW_CONFIGS: list[tuple] | None = None

    def _get_window_configs(self) -> list[tuple]:
        if self._WINDOW_CONFIGS is None:
            self._WINDOW_CONFIGS = [
                (self.base_price_window, "config.base_price_config", "COLUMN_CONFIG", "base_price"),
                (self.instruments_info_window, "config.option_window", "COLUMN_CONFIG", "option_trading"),
                (self.risk_window, "config.risk_window_config", "RISK_COLUMN_CONFIG", "risk"),
                (self.fitted_vol_window, "config.vol_params_config", "COLUMN_CONFIG", "vol_params"),
                (self.fair_vol_window, "config.vol_params_config", "COLUMN_CONFIG", "vol_params"),
                (self.execution_window, "config.execution_window_config", "CONTROL_COLUMN_CONFIG", "execution"),
            ]
        return self._WINDOW_CONFIGS

    def _on_reload_config(self) -> None:
        self.config_manager.reload()
        self._reload_column_widths()
        self._reload_fonts()
        self._restore_all_window_states()
        self._log_window_event("Config reloaded from gui_config.json")

    def _reload_column_widths(self) -> None:
        for window, mod_name, attr_name, window_key in self._get_window_configs():
            try:
                mod = importlib.import_module(mod_name)
                importlib.reload(mod)
                new_config = getattr(mod, attr_name)
                table = (window.get_table_widget()
                         if hasattr(window, 'get_table_widget')
                         else window.table_widget)
                table.apply_column_widths(new_config)
            except Exception as e:
                print(f"Reload config for {window_key}: {e}")

    def _reload_fonts(self) -> None:
        import config.fonts
        importlib.reload(config.fonts)

        from PyQt6.QtGui import QFont
        font = QFont(config.fonts.FONT_FAMILY, config.fonts.FONT_SIZE_TABLE_DEFAULT)
        font.setHintingPreference(config.fonts.HINTING)
        QApplication.instance().setFont(font)

        font_map = {
            "option_trading": (config.fonts.FONT_SIZE_OPTION_GRID, config.fonts.HEADER_SIZE_OPTION_GRID),
            "base_price": (config.fonts.FONT_SIZE_TABLE_LARGE, config.fonts.HEADER_SIZE_DEFAULT),
        }
        default_fonts = (config.fonts.FONT_SIZE_TABLE_DEFAULT, config.fonts.HEADER_SIZE_DEFAULT)

        for window, _, _, window_key in self._get_window_configs():
            try:
                table = (window.get_table_widget()
                         if hasattr(window, 'get_table_widget')
                         else window.table_widget)
                tbl_size, hdr_size = font_map.get(window_key, default_fonts)
                table.apply_fonts(
                    config.fonts.FONT_FAMILY, tbl_size,
                    config.fonts.FONT_FAMILY_HEADER, hdr_size,
                )
            except Exception as e:
                print(f"Reload fonts for {window_key}: {e}")

        try:
            tbl_size = config.fonts.FONT_SIZE_TABLE_LARGE
            hdr_size = config.fonts.HEADER_SIZE_DEFAULT
            for table in [
                self.parameter_window.table_widget,
                self.parameter_window.other_retreat_table,
                self.width_parameter_window.table_widget,
            ]:
                table.apply_fonts(
                    config.fonts.FONT_FAMILY, tbl_size,
                    config.fonts.FONT_FAMILY_HEADER, hdr_size,
                )
        except Exception as e:
            print(f"Reload fonts for parameter tables: {e}")

    def _on_view_defaults(self) -> None:
        self.config_manager.preview_defaults()
        self._on_reload_config()
        self._log_window_event(
            "Previewing defaults (not saved - use Save Layout to keep, Reload Config to revert)"
        )
