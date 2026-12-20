# this still works so im not touching it
# it still works dont touch it

import asyncio
import json
import logging
import os
from datetime import datetime
import aiohttp

from bot import constants

# Constants
REPO_OWNER = "FNLookup"
REPO_NAME = "data"
FILE_PATH = "festival/spark-tracks.json"
API_URL = f"https://api.github.com/repos/{REPO_OWNER}/{REPO_NAME}"
COMMITS_URL = f"{API_URL}/commits"
DOWNLOAD_DIR = "./json"

GITHUB_TOKEN = constants.GITHUB_PAT

async def get_commit_history(session: aiohttp.ClientSession):
    headers = {}
    if GITHUB_TOKEN:
        headers["Authorization"] = f"token {GITHUB_TOKEN}"

    params = {"path": FILE_PATH, "per_page": 100}
    all_commits = []
    page = 1

    while True:
        params["page"] = page
        url = f'{COMMITS_URL}?' + '&'.join([f'{k}={v}' for k, v in params.items()])
        logging.debug(f'[GET] {url}')
        async with session.get(url, headers=headers) as response:
            response.raise_for_status()
            text = await response.text()

        commits = await asyncio.to_thread(json.loads, text)
        if not commits:
            break

        reached_known = False
        for commit in commits:
            commit_timestamp = commit["commit"]["committer"]["date"]
            if already_downloaded(commit_timestamp):
                reached_known = True
                break
            all_commits.append(commit)

        if reached_known:
            break

        page += 1

    return all_commits

def format_commit_timestamp(commit_timestamp):
    try:
        formatted_timestamp = datetime.strptime(commit_timestamp, "%Y-%m-%dT%H:%M:%S.%fZ").strftime("%Y-%m-%dT%H.%M.%S")
    except ValueError:
        formatted_timestamp = datetime.strptime(commit_timestamp, "%Y-%m-%dT%H:%M:%S%z").strftime("%Y-%m-%dT%H.%M.%S")
    
    return formatted_timestamp

def _write_file(file_path: str, content: str):
    if not os.path.exists(DOWNLOAD_DIR):
        os.makedirs(DOWNLOAD_DIR)
    with open(file_path, 'w', encoding='utf-8') as f:
        f.write(content)

async def download_file_at_commit(session: aiohttp.ClientSession, commit_sha, commit_timestamp):
    headers = {}
    if GITHUB_TOKEN:
        headers["Authorization"] = f"token {GITHUB_TOKEN}"

    raw_url = f"https://raw.githubusercontent.com/{REPO_OWNER}/{REPO_NAME}/{commit_sha}/{FILE_PATH}"
    logging.debug(f'[GET] {raw_url}')
    async with session.get(raw_url, headers=headers) as response:
        response.raise_for_status()
        text = await response.text()

    formatted_timestamp = format_commit_timestamp(commit_timestamp)
    file_name = f"spark-tracks_{formatted_timestamp}.json"
    file_path = os.path.join(DOWNLOAD_DIR, file_name)

    await asyncio.to_thread(_write_file, file_path, text)

    logging.debug(f"Downloaded: {file_name}")

def already_downloaded(commit_timestamp):
    formatted_timestamp = format_commit_timestamp(commit_timestamp)
    file_name = f"spark-tracks_{formatted_timestamp}.json"
    file_path = os.path.join(DOWNLOAD_DIR, file_name)

    # Check if this file already exists
    return os.path.exists(file_path)

async def main():
    async with aiohttp.ClientSession() as session:
        commit_history = await get_commit_history(session)

        for commit in commit_history:
            commit_sha = commit["sha"]
            commit_timestamp = commit["commit"]["committer"]["date"]

            if already_downloaded(commit_timestamp):
                continue

            await download_file_at_commit(session, commit_sha, commit_timestamp)

if __name__ == "__main__":
    # main()
    print('not supported')
