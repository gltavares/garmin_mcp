"""Unit tests for lifestyle logging write tools."""

import json

import pytest
from mcp.server.fastmcp import FastMCP

from garmin_mcp import health_wellness


MOCK_BEHAVIORS = [
    {
        "behaviourId": 1,
        "name": "Alcohol",
        "category": "NUTRITION",
        "measurementType": "QUANTITY",
        "subTypes": [{"subTypeId": 11, "name": "Beer"}],
        "tracked": True,
    },
    {
        "behaviourId": 2,
        "name": "Caffeine",
        "category": "NUTRITION",
        "measurementType": "NONE",
        "subTypes": None,
        "tracked": False,
    },
]


@pytest.fixture
def app_with_health_wellness(mock_garmin_client):
    health_wellness.configure(mock_garmin_client)
    app = FastMCP("Test Lifestyle Logging")
    return health_wellness.register_tools(app)


def _text(result) -> str:
    return result[0][0].text


@pytest.mark.asyncio
async def test_get_lifestyle_behaviors_returns_json(
    app_with_health_wellness, mock_garmin_client
):
    mock_garmin_client.get_lifestyle_behaviors.return_value = MOCK_BEHAVIORS

    result = await app_with_health_wellness.call_tool(
        "get_lifestyle_behaviors",
        {"date": "2024-01-15"},
    )

    data = json.loads(_text(result))
    assert data[0]["behaviourId"] == 1
    assert data[1]["tracked"] is False
    mock_garmin_client.get_lifestyle_behaviors.assert_called_once_with("2024-01-15")


@pytest.mark.asyncio
async def test_get_lifestyle_behaviors_empty(
    app_with_health_wellness, mock_garmin_client
):
    mock_garmin_client.get_lifestyle_behaviors.return_value = []

    result = await app_with_health_wellness.call_tool(
        "get_lifestyle_behaviors",
        {"date": "2024-01-15"},
    )

    assert _text(result) == "No lifestyle behaviors found for 2024-01-15"


@pytest.mark.asyncio
async def test_get_lifestyle_behaviors_error(
    app_with_health_wellness, mock_garmin_client
):
    mock_garmin_client.get_lifestyle_behaviors.side_effect = RuntimeError("boom")

    result = await app_with_health_wellness.call_tool(
        "get_lifestyle_behaviors",
        {"date": "2024-01-15"},
    )

    assert _text(result) == "Error retrieving lifestyle behaviors: boom"


@pytest.mark.asyncio
async def test_set_tracked_lifestyle_behaviors_with_date(
    app_with_health_wellness, mock_garmin_client
):
    echoed = {
        "trackedBehaviours": [1, 2],
        "calendarDate": "2024-01-15",
        "userProfilePk": 99,
    }
    mock_garmin_client.set_tracked_lifestyle_behaviors.return_value = echoed

    result = await app_with_health_wellness.call_tool(
        "set_tracked_lifestyle_behaviors",
        {"behavior_ids": [1, 2], "date": "2024-01-15"},
    )

    assert json.loads(_text(result)) == echoed
    mock_garmin_client.set_tracked_lifestyle_behaviors.assert_called_once_with(
        [1, 2], cdate="2024-01-15"
    )


@pytest.mark.asyncio
async def test_set_tracked_lifestyle_behaviors_defaults_date_to_none(
    app_with_health_wellness, mock_garmin_client
):
    mock_garmin_client.set_tracked_lifestyle_behaviors.return_value = {
        "trackedBehaviours": [1],
    }

    result = await app_with_health_wellness.call_tool(
        "set_tracked_lifestyle_behaviors",
        {"behavior_ids": [1]},
    )

    assert json.loads(_text(result))["trackedBehaviours"] == [1]
    mock_garmin_client.set_tracked_lifestyle_behaviors.assert_called_once_with(
        [1], cdate=None
    )


@pytest.mark.asyncio
async def test_set_tracked_lifestyle_behaviors_empty_list_untracks_all(
    app_with_health_wellness, mock_garmin_client
):
    mock_garmin_client.set_tracked_lifestyle_behaviors.return_value = {
        "trackedBehaviours": [],
    }

    result = await app_with_health_wellness.call_tool(
        "set_tracked_lifestyle_behaviors",
        {"behavior_ids": [], "date": "2024-01-15"},
    )

    assert json.loads(_text(result))["trackedBehaviours"] == []
    mock_garmin_client.set_tracked_lifestyle_behaviors.assert_called_once_with(
        [], cdate="2024-01-15"
    )


@pytest.mark.asyncio
async def test_set_tracked_lifestyle_behaviors_none_result_returns_success(
    app_with_health_wellness, mock_garmin_client
):
    mock_garmin_client.set_tracked_lifestyle_behaviors.return_value = None

    result = await app_with_health_wellness.call_tool(
        "set_tracked_lifestyle_behaviors",
        {"behavior_ids": [1], "date": "2024-01-15"},
    )

    payload = json.loads(_text(result))
    assert payload["status"] == "success"
    assert payload["behavior_ids"] == [1]
    assert payload["date"] == "2024-01-15"


@pytest.mark.asyncio
async def test_set_tracked_lifestyle_behaviors_error(
    app_with_health_wellness, mock_garmin_client
):
    mock_garmin_client.set_tracked_lifestyle_behaviors.side_effect = ValueError(
        "behavior_ids must be a list"
    )

    result = await app_with_health_wellness.call_tool(
        "set_tracked_lifestyle_behaviors",
        {"behavior_ids": [1]},
    )

    assert "Error setting tracked lifestyle behaviors" in _text(result)


@pytest.mark.asyncio
async def test_log_lifestyle_behavior_yes_no_defaults(
    app_with_health_wellness, mock_garmin_client
):
    mock_garmin_client.log_lifestyle_behavior.return_value = None

    result = await app_with_health_wellness.call_tool(
        "log_lifestyle_behavior",
        {"behavior_id": 2, "date": "2024-01-15"},
    )

    payload = json.loads(_text(result))
    assert payload["status"] == "success"
    assert payload["behavior_id"] == 2
    assert payload["logged"] is True
    mock_garmin_client.log_lifestyle_behavior.assert_called_once_with(
        2,
        "2024-01-15",
        logged=True,
        amount=None,
        sub_type_amounts=None,
    )


@pytest.mark.asyncio
async def test_log_lifestyle_behavior_logged_false(
    app_with_health_wellness, mock_garmin_client
):
    mock_garmin_client.log_lifestyle_behavior.return_value = None

    result = await app_with_health_wellness.call_tool(
        "log_lifestyle_behavior",
        {"behavior_id": 2, "date": "2024-01-15", "logged": False},
    )

    payload = json.loads(_text(result))
    assert payload["logged"] is False
    mock_garmin_client.log_lifestyle_behavior.assert_called_once_with(
        2,
        "2024-01-15",
        logged=False,
        amount=None,
        sub_type_amounts=None,
    )


@pytest.mark.asyncio
async def test_log_lifestyle_behavior_with_amount(
    app_with_health_wellness, mock_garmin_client
):
    mock_garmin_client.log_lifestyle_behavior.return_value = None

    result = await app_with_health_wellness.call_tool(
        "log_lifestyle_behavior",
        {"behavior_id": 1, "date": "2024-01-15", "amount": 2},
    )

    payload = json.loads(_text(result))
    assert payload["amount"] == 2
    mock_garmin_client.log_lifestyle_behavior.assert_called_once_with(
        1,
        "2024-01-15",
        logged=True,
        amount=2,
        sub_type_amounts=None,
    )


@pytest.mark.asyncio
async def test_log_lifestyle_behavior_with_sub_type_amounts(
    app_with_health_wellness, mock_garmin_client
):
    mock_garmin_client.log_lifestyle_behavior.return_value = None

    result = await app_with_health_wellness.call_tool(
        "log_lifestyle_behavior",
        {
            "behavior_id": 1,
            "date": "2024-01-15",
            "sub_type_amounts": {"11": 1, "12": 2},
        },
    )

    payload = json.loads(_text(result))
    assert payload["sub_type_amounts"] == {"11": 1, "12": 2}
    mock_garmin_client.log_lifestyle_behavior.assert_called_once_with(
        1,
        "2024-01-15",
        logged=True,
        amount=None,
        sub_type_amounts={"11": 1, "12": 2},
    )


@pytest.mark.asyncio
async def test_log_lifestyle_behavior_returns_library_payload(
    app_with_health_wellness, mock_garmin_client
):
    mock_garmin_client.log_lifestyle_behavior.return_value = {"logStatus": "YES"}

    result = await app_with_health_wellness.call_tool(
        "log_lifestyle_behavior",
        {"behavior_id": 2, "date": "2024-01-15"},
    )

    assert json.loads(_text(result)) == {"logStatus": "YES"}


@pytest.mark.asyncio
async def test_log_lifestyle_behavior_error(
    app_with_health_wellness, mock_garmin_client
):
    mock_garmin_client.log_lifestyle_behavior.side_effect = ValueError(
        "pass amount or sub_type_amounts, not both"
    )

    result = await app_with_health_wellness.call_tool(
        "log_lifestyle_behavior",
        {
            "behavior_id": 1,
            "date": "2024-01-15",
            "amount": 1,
            "sub_type_amounts": {"11": 1},
        },
    )

    assert "Error logging lifestyle behavior" in _text(result)


@pytest.mark.asyncio
async def test_clear_lifestyle_behavior_log_success(
    app_with_health_wellness, mock_garmin_client
):
    mock_garmin_client.clear_lifestyle_behavior_log.return_value = None

    result = await app_with_health_wellness.call_tool(
        "clear_lifestyle_behavior_log",
        {"behavior_id": 1, "date": "2024-01-15"},
    )

    payload = json.loads(_text(result))
    assert payload["status"] == "success"
    assert payload["behavior_id"] == 1
    assert payload["date"] == "2024-01-15"
    mock_garmin_client.clear_lifestyle_behavior_log.assert_called_once_with(
        1, "2024-01-15"
    )


@pytest.mark.asyncio
async def test_clear_lifestyle_behavior_log_returns_library_payload(
    app_with_health_wellness, mock_garmin_client
):
    mock_garmin_client.clear_lifestyle_behavior_log.return_value = {"cleared": True}

    result = await app_with_health_wellness.call_tool(
        "clear_lifestyle_behavior_log",
        {"behavior_id": 1, "date": "2024-01-15"},
    )

    assert json.loads(_text(result)) == {"cleared": True}


@pytest.mark.asyncio
async def test_clear_lifestyle_behavior_log_error(
    app_with_health_wellness, mock_garmin_client
):
    mock_garmin_client.clear_lifestyle_behavior_log.side_effect = RuntimeError(
        "not found"
    )

    result = await app_with_health_wellness.call_tool(
        "clear_lifestyle_behavior_log",
        {"behavior_id": 1, "date": "2024-01-15"},
    )

    assert _text(result) == "Error clearing lifestyle behavior log: not found"
