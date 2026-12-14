from types import SimpleNamespace
from typing import cast

from dxkuma_bot.adapters.nonebot.ctx import Ctx
from dxkuma_bot.application.menus import _fit, buttons_for
from dxkuma_bot.application.registry import Button, MenuPage


def _ctx() -> Ctx:
    return cast(Ctx, SimpleNamespace(scene="group", openid="u", user_id=1))


def _page(count: int, label: str = "按") -> MenuPage:
    return MenuPage(
        id="page.test",
        title="测试",
        buttons=tuple(Button(action="open", label=label) for _ in range(count)),
    )


def _rows(count: int, label: str = "按") -> list[int]:
    return [len(row) for row in buttons_for(_ctx(), _page(count, label))]


def test_sixteen_prefers_four_by_four() -> None:
    assert _rows(16) == [4, 4, 4, 4]


def test_six_avoids_five_plus_one() -> None:
    assert _rows(6) == [4, 2]


def test_eleven_avoids_five_five_one() -> None:
    assert _rows(11) == [4, 4, 3]


def test_five_fits_one_row() -> None:
    assert _rows(5) == [5]


def test_long_label_downgrades_and_balances() -> None:
    assert _rows(5, "很长很长") == [3, 2]


def test_many_labels_stay_within_five_rows() -> None:
    rows = _rows(24, "随机迪拉熊")
    assert len(rows) <= 5
    assert sum(rows) == 24


def test_short_label_is_used_and_truncated() -> None:
    page = MenuPage(
        id="page.test",
        title="测试",
        buttons=(
            Button(action="open", label="标准差 B50", short="标准"),
            Button(action="open", label="随机迪拉熊"),
            Button(action="open", label="按"),
        ),
    )
    rows = buttons_for(_ctx(), page)
    labels = [button.render_data.label for row in rows for button in row]
    assert labels == ["标准", "随机迪拉", "按"]


def test_five_columns_allows_two_chars() -> None:
    assert _rows(5, "长长") == [5]
    assert _rows(5, "长长长") == [3, 2]


def test_four_columns_allows_three_chars() -> None:
    assert _rows(16, "长长长") == [4, 4, 4, 4]


def test_enter_text_renders_enter_button_without_explicit_kind() -> None:
    page = MenuPage(
        id="page.test",
        title="测试",
        buttons=(Button(action="enter", label="B50", enter_text="b50 "),),
    )
    button = buttons_for(_ctx(), page)[0][0]
    assert button.action.type == 2
    assert button.id.endswith("b50 ")


def test_fit_respects_display_width() -> None:
    assert _fit("随机迪拉熊", 8) == "随机迪拉"
    assert _fit("AB", 8) == "AB"
