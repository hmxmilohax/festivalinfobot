from datetime import datetime, timezone
import difflib
import logging

import discord
import requests
from bot import constants
from discord.ext import commands
from bot.embeds import SearchEmbedHandler

class ShopCommandHandler:
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self.search_embed_handler = SearchEmbedHandler()

    def create_embeds(self, shop_tracks, title, content_tracks):
        embeds = []

        for i in range(0, len(shop_tracks), 5):
            embed = discord.Embed(title=title, colour=constants.ACCENT_COLOUR)
            chunk = shop_tracks[i:i + 5]

            for track in chunk: # track is in epic format
                in_date = track['meta'].get('inDate')
                out_date = track['meta'].get('outDate')
                in_date_display = constants.format_date(in_date)
                out_date_display = constants.format_date(out_date)
                
                template_id = track['meta'].get('templateId')
                jam_track = discord.utils.find(lambda jt: jt['track']['ti'] == template_id, content_tracks)

                if jam_track:
                    difficulty_data = jam_track['track'].get('in', {})
                    difficulty_str = constants.generate_difficulty_string(difficulty_data)
                else:
                    difficulty_str = "No difficulty data available"

                embed.add_field(
                    name="",
                    value=f"**\\• {jam_track['track']['tt']}** - *{jam_track['track']['an']}*\nAvailable {in_date_display} through {out_date_display}\n"
                        f"{difficulty_str}",
                    inline=False
                )

            embeds.append(embed)

        return embeds

    async def handle_interaction(self, interaction:discord.Interaction):
        shop_tracks = self.fetch_shop_tracks()
        jam_tracks = constants.get_jam_tracks() # Fix circular import...

        await interaction.response.defer()

        def title_from_template_id(template_id) -> str:
            return discord.utils.find(lambda jt: jt['track']['ti'] == template_id, jam_tracks)['track']['tt']
        
        shop_tracks.sort(key=lambda offer: title_from_template_id(offer['meta']['templateId']).lower())

        total_tracks = len(shop_tracks)
        title = f"Shop Jam Tracks (Total: {total_tracks})"

        embeds = self.create_embeds(shop_tracks, title, jam_tracks)
        view = constants.PaginatorView(embeds, interaction.user.id)
        view.message = await interaction.edit_original_response(embed=view.get_embed(), view=view)

    def fetch_shop_tracks(self) -> list:
        logging.debug(f'[GET] {constants.FN_CATALOG}')
        headers = {
            'Authorization': self.bot.oauth_manager.session_token
        }
        response = requests.get(constants.FN_CATALOG, headers=headers)
        if response.status_code == 401 or response.status_code == 403:
            self.bot.oauth_manager._create_token()
            raise Exception('Please try again.')

        data = response.json()

        storefront = discord.utils.find(lambda storefront: storefront['name'] == 'BRWeeklyStorefront', data['storefronts'])
        shop_tracks = list(filter(lambda item: item['meta']['templateId'].startswith('SparksSong:'), storefront['catalogEntries']))
        return shop_tracks
