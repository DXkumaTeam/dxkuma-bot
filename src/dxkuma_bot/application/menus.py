from __future__ import annotations

import asyncio
import logging
import math
import unicodedata
from collections.abc import Awaitable, Callable

from dxkuma_bot.adapters.nonebot.ctx import Ctx
from dxkuma_bot.adapters.nonebot.features.gallery_picture import helpers
from dxkuma_bot.adapters.nonebot.send import (
    action_button,
    enter_button,
    escape_markdown,
    inline_image,
    link_button,
)
from dxkuma_bot.application.payload import Payload
from dxkuma_bot.application.registry import (
    MAX_ROWS,
    Button,
    ButtonKind,
    MenuPage,
    registry,
)
from dxkuma_bot.config import settings

ROOT_PAGES = {"group": "root.group", "c2c": "root.c2c"}
MAX_COLS = 5
MIN_COLS = 3
WIDTH_LIMIT = {5: 6, 4: 8, 3: 10, 2: 14, 1: 18}

logger = logging.getLogger("dxkuma_bot.menus")

OpenHandler = Callable[[Ctx], Awaitable[None]]

open_handlers: dict[str, OpenHandler] = {}


def on_open(page_id: str):
    def wrap(func: OpenHandler) -> OpenHandler:
        open_handlers[page_id] = func
        return func

    return wrap


def prefix_for(scene: str) -> str:
    if scene == "group" and settings.command_start_set:
        return f"{sorted(settings.command_start_set)[0]} "
    return ""


def _width(text: str) -> int:
    return sum(2 if unicodedata.east_asian_width(ch) in "WFA" else 1 for ch in text)


def _fit(text: str, limit: int) -> str:
    out = ""
    used = 0
    for ch in text:
        step = 2 if unicodedata.east_asian_width(ch) in "WFA" else 1
        if used + step > limit:
            break
        out += ch
        used += step
    return out


def _columns(count: int) -> int:
    return max(MIN_COLS if count > MIN_COLS else count, math.ceil(count / MAX_ROWS))


def _layout(buttons: list[Button]) -> tuple[list[str], int]:
    labels = [button.short or button.label for button in buttons]
    minimum = _columns(len(buttons))
    cols = minimum
    for candidate in (MAX_COLS, MAX_COLS - 1, MIN_COLS):
        if candidate < minimum:
            continue
        if len(buttons) > candidate and len(buttons) % candidate == 1:
            continue
        if all(_width(label) <= WIDTH_LIMIT[candidate] for label in labels):
            cols = candidate
            break
    limit = WIDTH_LIMIT.get(cols, WIDTH_LIMIT[MIN_COLS])
    return [_fit(label, limit) for label in labels], cols


def _to_button(ctx: Ctx, page: MenuPage, button: Button, label: str) -> object:
    if button.kind == ButtonKind.LINK and button.url:
        return link_button(label, button.url)
    if button.kind == ButtonKind.ENTER and button.enter_text:
        return enter_button(label, prefix_for(ctx.scene) + button.enter_text)
    payload = Payload.create(
        scene=ctx.scene,
        menu=page.id,
        action=button.action,
        args=button.args,
        uid=ctx.user_id,
    )
    return action_button(
        label,
        payload,
        uid=ctx.openid,
        style=button.style,
        mutex=button.mutex,
        visited_label=button.visited_label,
        modal=button.modal,
    )


def buttons_for(ctx: Ctx, page: MenuPage) -> list[list]:
    labels, cols = _layout(list(page.buttons))
    rows: list[list] = []
    row: list = []
    for button, label in zip(page.buttons, labels, strict=True):
        row.append(_to_button(ctx, page, button, label))
        if len(row) == cols:
            rows.append(row)
            row = []
    if row:
        rows.append(row)
    return rows


async def open_page(ctx: Ctx, page_id: str) -> None:
    if ctx.scene == "c2c" and registry.page_by_id(f"{page_id}.c2c"):
        page_id = f"{page_id}.c2c"
    page = registry.page_by_id(page_id)
    if page is None:
        await ctx.send.text("找不到这个页面呢~")
        return
    rows = buttons_for(ctx, page)
    body = f"**{escape_markdown(page.title)}**"
    if ctx.display_name:
        body += "\r\n\r\n" + escape_markdown(f"{ctx.display_name}，想做什么mai~")
    await ctx.send.send(markdown=body, keyboard_rows=rows, at_sender=True)
    hook = open_handlers.get(page.id)
    if hook is not None:
        await hook(ctx)


def _version_banner() -> str:
    try:
        major, minor, patch = settings.version.split(".")
        letter = "Z" * (int(patch) // 26) + chr(ord("A") + int(patch) % 26)
        return f"Ver.DX{major}.{minor}-{letter}"
    except ValueError:
        return f"Ver.DX{settings.version}"


async def open_root(ctx: Ctx) -> None:
    page_id = ROOT_PAGES.get(ctx.scene)
    page = registry.page_by_id(page_id) if page_id else None
    if page is None:
        await ctx.send.text("主菜单还没配置好呢~")
        return
    rows = buttons_for(ctx, page)
    path = helpers.BOT_CONTENT / "cmd_list.png"
    logger.info("open_root scene=%s path=%s exists=%s", ctx.scene, path, path.is_file())
    try:
        content = await asyncio.to_thread(path.read_bytes)
        body = await inline_image(content, "指令大全")
    except Exception:
        logger.warning("静态帮助图发送失败", exc_info=True)
        body = escape_markdown(page.title)
    body += "\r\n\r\n" + _version_banner()
    body += "\r\n点击 https://www.dxkuma.bot/ 获取更多信息mai~"
    if ctx.display_name:
        body += "\r\n\r\n" + escape_markdown(f"{ctx.display_name}，想做什么mai~")
    await ctx.send.send(markdown=body, keyboard_rows=rows, at_sender=True)
