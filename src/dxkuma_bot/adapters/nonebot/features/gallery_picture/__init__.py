from __future__ import annotations

import asyncio
import random

from dxkuma_bot.adapters.http.renderer import render_client
from dxkuma_bot.adapters.nonebot.send import (
    action_button,
    escape_markdown,
    inline_image,
)
from dxkuma_bot.adapters.storage import (
    MediaUnavailable,
    thumbnail_data_url,
)
from dxkuma_bot.application import commands
from dxkuma_bot.application.payload import Payload
from dxkuma_bot.application.registry import Entry, Scene

from . import helpers

RAND_PIC = Entry(
    id="gallery.picture",
    title="随机迪拉熊色图",
    aliases=(
        r"(?:随机)?(?:迪拉熊|dlx)(?:色图|涩图|st|nsfw)?",
        r"(?:色图|涩图|st|nsfw)?",
    ),
    scenes=frozenset({Scene.GROUP}),
    bypass_prefix=True,
    panel=True,
    panel_text="随机迪拉熊",
)

groups: dict[str, list] = {}


def caption_data(item_id: str, like_count: int, thumbnail_url: str) -> dict:
    return {
        "itemId": item_id,
        "likeCount": like_count,
        "thumbnailUrl": thumbnail_url,
        "nsfw": False,
    }


def _pick_picture() -> bytes | None:
    files = helpers.list_pictures(helpers.SFW_DIR)
    if not files:
        return None
    for _ in range(3):
        candidate = random.choice(files)
        if helpers.check_image(candidate):
            return candidate.read_bytes()
    return None


@commands.command(RAND_PIC)
async def _random_picture(ctx, params) -> None:  # type: ignore[no-untyped-def]
    if ctx.group_id is None:
        return
    text = ctx.event.get_plaintext().strip()
    if not helpers.picture_text_ok(text):
        return
    if not helpers.pinyin_matches(text, helpers.PICTURE_PINYIN):
        return

    content = await asyncio.to_thread(_pick_picture)
    if content is None:
        await helpers.send_sticker(ctx, "迪拉熊不准你看！", "block.png")
        return

    value = helpers.item_id(content)
    poll = await helpers.poll_count(value)
    try:
        thumb = await asyncio.to_thread(thumbnail_data_url, content)
        rendered = await render_client.render(
            "gallery-caption",
            caption_data(value, poll, thumb),
            scene="group",
        )
        markdown = await inline_image(rendered.content, value)
    except Exception:
        try:
            markdown = await inline_image(content, value)
        except MediaUnavailable:
            markdown = escape_markdown(f"编号 {value} 的图发不出来，稍后再试吧~")

    payload = Payload.create(
        scene=ctx.scene,
        menu="page.gallery",
        action="like",
        args={"item_id": value},
        uid=ctx.user_id,
    )
    button = action_button("👍点赞", payload, uid=ctx.openid)
    message_id = await ctx.send.send(markdown=markdown, keyboard_rows=[[button]])
    if message_id:
        await helpers.register_message(ctx.group_id, message_id, value)

    now = helpers.local_now()
    group = helpers.hit_rate_limit(groups, ctx.group_openid or "", now)
    await helpers.update_ranking(ctx.user_id, "sfw")
    await ctx.send.text(await helpers.reward_text(ctx.user_id))

    if len(group) > helpers.LIMIT_TIMES:
        reminder = "迪拉熊提醒你：注意不要过度刷屏，给别人带来困扰mai~"
        await ctx.send.text(reminder)
