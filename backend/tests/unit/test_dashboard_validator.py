from app.modules.dashboards.validator import validate_dashboard_config


def _valid_sample_dashboard() -> dict:
    return {
        "schema_version": "1.0",
        "name": "Plant A Monitoring",
        "layout": {"columns": 12, "row_height": 80, "gap": 16},
        "widgets": [
            {
                "widget_key": "W-001",
                "type": "line_chart",
                "title": "Temperature Trend",
                "position": {"x": 0, "y": 0, "w": 6, "h": 4},
                "data_binding": {
                    "source_kind": "telemetry",
                    "device_ids": ["DEV-001"],
                    "metrics": ["temperature"],
                    "aggregation": "avg",
                    "interval": "1h",
                },
                "visual_config": {"smooth": True},
            },
            {
                "widget_key": "W-002",
                "type": "gauge",
                "title": "Current Temp",
                "position": {"x": 6, "y": 0, "w": 6, "h": 4},
                "data_binding": {
                    "source_kind": "telemetry",
                    "device_ids": ["DEV-001"],
                    "metrics": ["temperature"],
                    "aggregation": "latest",
                },
            },
        ],
    }


def test_valid_12_column_dashboard_passes():
    res = validate_dashboard_config(
        _valid_sample_dashboard(),
        allowed_devices={"DEV-001": {"temperature", "humidity"}},
    )
    assert res.valid is True
    assert res.errors == []
    assert res.parsed is not None


def test_dashboard_rejects_grid_overflow_duplicate_keys_and_unsupported_widgets():
    overflow = _valid_sample_dashboard()
    overflow["widgets"][1]["position"]["x"] = 8  # 8 + 6 = 14 > 12
    assert validate_dashboard_config(overflow).valid is False

    dup = _valid_sample_dashboard()
    dup["widgets"][1]["widget_key"] = "W-001"
    assert validate_dashboard_config(dup).valid is False

    bad_type = _valid_sample_dashboard()
    bad_type["widgets"][0]["type"] = "arbitrary_react_eval_widget"
    assert validate_dashboard_config(bad_type).valid is False


def test_dashboard_rejects_executable_js_and_unknown_devices():
    xss = _valid_sample_dashboard()
    xss["widgets"][0]["title"] = "<script>alert(1)</script>"
    res_xss = validate_dashboard_config(xss)
    assert res_xss.valid is False

    fn_js = _valid_sample_dashboard()
    fn_js["widgets"][0]["visual_config"] = {"formatter": "(v) => eval(v)"}
    assert validate_dashboard_config(fn_js).valid is False

    unknown_dev = _valid_sample_dashboard()
    res_dev = validate_dashboard_config(
        unknown_dev, allowed_devices={"DEV-999": {"temperature"}}
    )
    assert res_dev.valid is False
    assert "DEV-001" in res_dev.errors[0]
