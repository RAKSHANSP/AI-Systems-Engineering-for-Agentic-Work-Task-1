"""Tests for Workflow 2: Intelligent Rule-Based Query Routing."""

from __future__ import annotations

from workflows.routing import execute_routing_workflow


def test_routing_smartphone_query():
    res = execute_routing_workflow("Compare two smartphones based on camera quality.")
    assert res["selected_agent"] == "Smartphone Comparison Agent"
    assert res["detected_category"] == "Smartphones"
    assert "camera_quality" in res["detected_intents"]
    assert res["executed_agents"] == ["Smartphone Comparison Agent"]
    assert res["agent_response"]["recommended_product"]


def test_routing_laptop_query():
    res = execute_routing_workflow("Which laptop is better for software development?")
    assert res["selected_agent"] == "Laptop Comparison Agent"
    assert res["detected_category"] == "Laptops"
    assert "software_development" in res["detected_intents"]
    assert res["executed_agents"] == ["Laptop Comparison Agent"]


def test_routing_audio_query():
    res = execute_routing_workflow("Compare headphone battery life.")
    assert res["selected_agent"] == "Audio Product Agent"
    assert res["detected_category"] == "Headphones"
    assert "battery_endurance" in res["detected_intents"]
    assert res["executed_agents"] == ["Audio Product Agent"]


def test_routing_appliance_query():
    res = execute_routing_workflow("Which refrigerator consumes less electricity?")
    assert res["selected_agent"] == "Home Appliance Agent"
    assert res["detected_category"] == "Home Appliances"
    assert "energy_efficiency" in res["detected_intents"]
    assert res["executed_agents"] == ["Home Appliance Agent"]


def test_routing_general_query_and_ambiguous_clarification():
    res_chair = execute_routing_workflow("Compare two office chairs.")
    assert res_chair["selected_agent"] == "General Product Comparison Agent"
    assert res_chair["needs_clarification"] is False

    res_ambig = execute_routing_workflow("Help me pick the right one.")
    assert res_ambig["selected_agent"] == "General Product Comparison Agent"
    assert res_ambig["confidence"] == "low"
    assert res_ambig["needs_clarification"] is True
    assert res_ambig["clarification_message"]
