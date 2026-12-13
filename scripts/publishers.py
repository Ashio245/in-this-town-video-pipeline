#!/usr/bin/env python3
"""Opt-in publishers for the daily BlockClip episode.

No credentials are stored in the repository. Each adapter is enabled only when
its required environment variables are present; otherwise it reports a clear
configuration status and does not make a network request.
"""

from __future__ import annotations

import json
import os
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import requests


GRAPH_VERSION = os.getenv("META_GRAPH_VERSION", "v23.0")


@dataclass
class PublishResult:
    platform: str
    status: str
    detail: str
    url: str | None = None


def _env(name: str) -> str | None:
    value = os.getenv(name)
    return value.strip() if value else None


def _json_response(response: requests.Response) -> dict[str, Any]:
    response.raise_for_status()
    data = response.json()
    if isinstance(data, dict) and data.get("error"):
        raise RuntimeError(str(data["error"]))
    return data


def publish_youtube(video: Path, title: str, description: str) -> PublishResult:
    token = _env("YOUTUBE_ACCESS_TOKEN")
    if not token:
        return PublishResult("youtube", "skipped", "set YOUTUBE_ACCESS_TOKEN")
    metadata = {
        "snippet": {
            "title": title[:100],
            "description": description,
            "categoryId": _env("YOUTUBE_CATEGORY_ID") or "24",
            "tags": ["In This Town", "BlockClip", "3D animation", "short story"],
        },
        "status": {"privacyStatus": _env("YOUTUBE_PRIVACY") or "public"},
    }
    with video.open("rb") as handle:
        response = requests.post(
            "https://www.googleapis.com/upload/youtube/v3/videos",
            params={"part": "snippet,status", "uploadType": "multipart"},
            headers={"Authorization": f"Bearer {token}"},
            files={
                "metadata": ("metadata.json", json.dumps(metadata), "application/json"),
                "video": (video.name, handle, "video/mp4"),
            },
            timeout=1800,
        )
    data = _json_response(response)
    video_id = data.get("id")
    return PublishResult("youtube", "published", f"video id {video_id}", f"https://youtu.be/{video_id}" if video_id else None)


def publish_facebook(video: Path, title: str, description: str) -> PublishResult:
    page_id = _env("FACEBOOK_PAGE_ID")
    token = _env("FACEBOOK_PAGE_ACCESS_TOKEN")
    if not page_id or not token:
        return PublishResult("facebook", "skipped", "set FACEBOOK_PAGE_ID and FACEBOOK_PAGE_ACCESS_TOKEN")
    with video.open("rb") as handle:
        response = requests.post(
            f"https://graph.facebook.com/{GRAPH_VERSION}/{page_id}/videos",
            data={
                "access_token": token,
                "title": title,
                "description": description,
                "published": "true",
            },
            files={"source": (video.name, handle, "video/mp4")},
            timeout=1800,
        )
    data = _json_response(response)
    video_id = data.get("id") or data.get("video_id")
    return PublishResult("facebook", "published", f"video id {video_id}", f"https://www.facebook.com/{video_id}" if video_id else None)


def publish_instagram(video: Path, title: str, description: str) -> PublishResult:
    ig_user_id = _env("INSTAGRAM_USER_ID")
    token = _env("INSTAGRAM_ACCESS_TOKEN") or _env("FACEBOOK_PAGE_ACCESS_TOKEN")
    public_url = _env("INSTAGRAM_VIDEO_URL")
    if not ig_user_id or not token or not public_url:
        return PublishResult(
            "instagram",
            "skipped",
            "set INSTAGRAM_USER_ID, INSTAGRAM_ACCESS_TOKEN (or FACEBOOK_PAGE_ACCESS_TOKEN), and INSTAGRAM_VIDEO_URL",
        )
    create = _json_response(requests.post(
        f"https://graph.facebook.com/{GRAPH_VERSION}/{ig_user_id}/media",
        data={"media_type": "REELS", "video_url": public_url, "caption": description, "access_token": token},
        timeout=60,
    ))
    container_id = create.get("id")
    if not container_id:
        raise RuntimeError("Instagram did not return a container id")
    for _ in range(60):
        status = _json_response(requests.get(
            f"https://graph.facebook.com/{GRAPH_VERSION}/{container_id}",
            params={"fields": "status_code,status", "access_token": token},
            timeout=30,
        ))
        if status.get("status_code") == "FINISHED":
            break
        if status.get("status_code") in {"ERROR", "EXPIRED"}:
            raise RuntimeError(f"Instagram container status: {status}")
        time.sleep(5)
    else:
        raise RuntimeError("Instagram container did not finish within five minutes")
    published = _json_response(requests.post(
        f"https://graph.facebook.com/{GRAPH_VERSION}/{ig_user_id}/media_publish",
        data={"creation_id": container_id, "access_token": token},
        timeout=60,
    ))
    media_id = published.get("id")
    return PublishResult("instagram", "published", f"media id {media_id}", None)


def publish_tiktok(video: Path, title: str, description: str) -> PublishResult:
    token = _env("TIKTOK_ACCESS_TOKEN")
    if not token:
        return PublishResult("tiktok", "skipped", "set TIKTOK_ACCESS_TOKEN")
    creator = _json_response(requests.post(
        "https://open.tiktokapis.com/v2/post/publish/creator_info/query/",
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        timeout=60,
    ))
    info = creator.get("data", {})
    privacy_options = info.get("privacy_level_options") or ["SELF_ONLY"]
    requested_privacy = _env("TIKTOK_PRIVACY") or "PUBLIC_TO_EVERYONE"
    privacy = requested_privacy if requested_privacy in privacy_options else privacy_options[0]
    init = _json_response(requests.post(
        "https://open.tiktokapis.com/v2/post/publish/video/init/",
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        json={"post_info": {"title": description[:2200], "privacy_level": privacy}, "source_info": {"source": "FILE_UPLOAD", "video_size": video.stat().st_size, "chunk_size": video.stat().st_size, "total_chunk_count": 1}},
        timeout=60,
    ))
    data = init.get("data", {})
    upload_url = data.get("upload_url")
    publish_id = data.get("publish_id")
    if not upload_url or not publish_id:
        raise RuntimeError("TikTok did not return upload_url and publish_id")
    with video.open("rb") as handle:
        upload = requests.put(
            upload_url,
            headers={"Content-Type": "video/mp4", "Content-Length": str(video.stat().st_size), "Content-Range": f"bytes 0-{video.stat().st_size - 1}/{video.stat().st_size}"},
            data=handle,
            timeout=1800,
        )
    upload.raise_for_status()
    return PublishResult("tiktok", "submitted", f"publish id {publish_id}; status must be polled by TikTok", None)


def publish_all(video: Path, title: str, description: str) -> list[PublishResult]:
    if _env("BLOCKCLIP_ARC_HANDOFF") == "1":
        return publish_arc_handoff(video, title, description)
    if _env("BLOCKCLIP_BROWSER_PUBLISH") == "1":
        return publish_browser(video, title, description)
    results: list[PublishResult] = []
    for publisher in (publish_youtube, publish_facebook, publish_instagram, publish_tiktok):
        platform = publisher.__name__.removeprefix("publish_")
        try:
            result = publisher(video, title, description)
        except Exception as exc:  # report one platform failure without blocking the others
            result = PublishResult(platform, "failed", str(exc))
        results.append(result)
    return results


def publish_browser(video: Path, title: str, description: str) -> list[PublishResult]:
    """Post through persistent logged-in web sessions using the local browser."""
    script = Path(__file__).with_name("browser_publish.js")
    requested = _env("BLOCKCLIP_BROWSER_PLATFORMS") or "youtube,facebook,instagram,tiktok"
    result = subprocess.run(
        ["node", str(script), str(video), title, description, requested],
        cwd=script.parent.parent,
        text=True,
        capture_output=True,
        timeout=3600,
        check=False,
    )
    if result.returncode != 0:
        detail = (result.stderr or result.stdout or "browser publisher failed").strip().splitlines()[-1]
        return [PublishResult(platform, "failed", detail) for platform in requested.split(",")]
    try:
        payload = json.loads(result.stdout.strip().splitlines()[-1])
    except (json.JSONDecodeError, IndexError):
        detail = (result.stdout or result.stderr or "browser publisher returned invalid output").strip()
        return [PublishResult(platform, "failed", detail) for platform in requested.split(",")]
    return [PublishResult(item["platform"], item["status"], item.get("detail", ""), item.get("url")) for item in payload]


def publish_arc_handoff(video: Path, title: str, description: str) -> list[PublishResult]:
    """Open logged-in Arc upload surfaces for a human final submit."""
    script = Path(__file__).with_name("arc_handoff.scpt")
    result = subprocess.run(
        ["osascript", str(script), str(video)],
        cwd=script.parent.parent,
        text=True,
        capture_output=True,
        timeout=60,
        check=False,
    )
    if result.returncode != 0:
        detail = (result.stderr or result.stdout or "Arc handoff failed").strip().splitlines()[-1]
        return [PublishResult(platform, "failed", detail) for platform in ("youtube", "facebook", "instagram", "tiktok")]
    detail = "Arc upload pages opened; final submit remains interactive"
    return [PublishResult(platform, "ready", detail) for platform in ("youtube", "facebook", "instagram", "tiktok")]
