#!/usr/bin/env python3
"""
get_session.py

Utility to generate a Telethon StringSession for use in TGSaas.
Run this LOCALLY (not in Docker) on a machine that can receive
Telegram SMS/call verification codes.

Usage:
    pip install telethon
    python get_session.py
"""
import asyncio
from telethon import TelegramClient
from telethon.sessions import StringSession


async def main():
    print("=" * 60)
    print("  TGSaas — Telegram Session Generator")
    print("  Get your API credentials at: https://my.telegram.org")
    print("=" * 60)
    print()

    api_id   = int(input("API ID   : ").strip())
    api_hash = input("API Hash : ").strip()
    phone    = input("Phone    : ").strip()  # e.g. +79001234567

    async with TelegramClient(StringSession(), api_id, api_hash) as client:
        await client.start(phone=phone)
        me = await client.get_me()

        print()
        print("=" * 60)
        print(f"  Logged in as: {me.first_name} (@{me.username})")
        print()
        print("  YOUR SESSION STRING (copy everything below this line):")
        print("-" * 60)
        print(client.session.save())
        print("-" * 60)
        print()
        print("  Paste this into the 'Import Session' dialog in TGSaas.")
        print("  Keep it secret — it grants full access to your account.")
        print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())
