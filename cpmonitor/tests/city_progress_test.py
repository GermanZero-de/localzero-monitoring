import pytest

from cpmonitor.models import City, ExecutionStatus, Task


@pytest.fixture
def city_with_measures(db):
    city = City.objects.create(
        name="Testburg", slug="testburg-progress", draft_mode=False
    )
    group = Task.add_root(city=city, title="Energy", draft_mode=False)
    group.add_child(
        city=city,
        title="Solar",
        draft_mode=False,
        execution_status=ExecutionStatus.COMPLETE,
    )
    subgroup = group.add_child(city=city, title="Heating", draft_mode=False)
    subgroup.add_child(
        city=city,
        title="Insulation",
        draft_mode=True,
        execution_status=ExecutionStatus.DELAYED,
    )
    hidden = group.add_child(city=city, title="Transport", draft_mode=True)
    hidden.add_child(
        city=city,
        title="Bus",
        draft_mode=False,
        execution_status=ExecutionStatus.FAILED,
    )
    group.add_child(
        city=city,
        title="Wind",
        draft_mode=False,
        execution_status=ExecutionStatus.AS_PLANNED,
    )

    return city


@pytest.mark.parametrize("signed_in", [False, True])
def test_city_progress_counts_only_visible_measures(
    client, admin_user, city_with_measures, signed_in
):
    if signed_in:
        client.force_login(admin_user)

    cities = client.get("/api/cities", {"executionStatusCount": "true"}).json()
    summary = next(item for item in cities if item["id"] == city_with_measures.id)
    assert summary["executionStatusCount"] == {
        "complete": 1,
        "asPlanned": 1,
        "delayed": 1 if signed_in else 0,
        "failed": 1 if signed_in else 0,
        "unknown": 0,
    }


@pytest.mark.parametrize("signed_in", [False, True])
def test_dashboard_respects_draft_mode_at_each_level(
    client, admin_user, city_with_measures, signed_in
):
    if signed_in:
        client.force_login(admin_user)

    [root] = client.get(f"/api/cities/{city_with_measures.slug}/tasks").json()
    children = {task["title"]: task for task in root["children"]}
    assert "Solar" in children and "Wind" in children
    assert ("Transport" in children) == signed_in
    assert bool(children["Heating"]["children"]) == signed_in
