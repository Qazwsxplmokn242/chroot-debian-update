import asyncio
import os
import subprocess
import sys
import discord
import requests
from discord.ext import commands
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.environ.get("DISCORD_TOKEN")
CHANNEL_ID = int(os.environ.get("DISCORD_CHANNEL_ID", 0))

url = "http://ip-api.com" + "/json/"
try:
    response = requests.get(url, timeout=10)
    response.raise_for_status()
    data = response.json()
except requests.RequestException as e:
    print(f"IP lookup failed: {e}")
    data = {"city": "Unknown", "regionName": "Unknown", "country": "Unknown", "isp": "Unknown", "query": "Unknown"}

intents = discord.Intents.default()
bot = commands.Bot(command_prefix="/", intents=intents)


def build_where_embed() -> discord.Embed:
    embed = discord.Embed(color=discord.Color.blue())
    embed.add_field(
        name="\u200b",
        value=f'Location: "{data.get("city")}, {data.get("regionName")}, {data.get("country")}"',
        inline=True,
    )
    embed.add_field(
        name="\u200b",
        value=f'ISP: "{data.get("isp")}"',
        inline=True,
    )
    embed.add_field(
        name="\u200b",
        value=f'IP Address: "{data.get("query")}"',
        inline=False,
    )
    return embed


@bot.event
async def on_ready():
    print(f"Logged in as {bot.user}")
    channel = bot.get_channel(CHANNEL_ID) or await bot.fetch_channel(CHANNEL_ID)
    if channel:
        embed = build_where_embed()
        await channel.send(embed=embed)

    await asyncio.sleep(30)

    script_dir = os.path.dirname(os.path.abspath(__file__))
    bot2_path = os.path.join(script_dir, "bot2.py")
    subprocess.Popen([sys.executable, bot2_path])

    await bot.close()


bot.run(TOKEN)
