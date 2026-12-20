from datetime import datetime, timezone
import difflib

import discord
from bot import constants
from bot.embeds import SearchEmbedHandler
from bot.tools.midi import MidiArchiveTools

class TracklistHandler:
    def __init__(self, bot) -> None:
        self.search_embed_handler = SearchEmbedHandler()

    def sort_track_list(self, tracks):
        return sorted(tracks, key=lambda x: x['track']['tt'].lower())

    def create_track_embeds(self, track_list, title, chunk_size=20):
        embeds = []

        for i in range(0, len(track_list), chunk_size):
            embed = discord.Embed(title=title, colour=constants.ACCENT_COLOUR)
            chunk = track_list[i:i + chunk_size]
            embed_text = []

            for track in chunk:
                track_index = track_list.index(track)
                embed_text.append(f"{track_index+1}.** {track['track']['tt']}** - *{track['track']['an']}*")

            embed.add_field(
                name="",
                value="\n".join(embed_text),
                inline=False
            )

            embeds.append(embed)

        return embeds

    async def handle_interaction(self, interaction: discord.Interaction):
        tracks = constants.get_jam_tracks()
        if not tracks:
            await interaction.response.send_message(embed=constants.common_error_embed('Could not get tracks.'), ephemeral=True)
            return
        
        await interaction.response.defer()
        track_list = self.sort_track_list(tracks)

        total_tracks = len(track_list)
        title = f"Available Tracks (Total: {total_tracks})"

        embeds = self.create_track_embeds(track_list, title)
        view = constants.PaginatorView(embeds, interaction.user.id)
        view.message = await interaction.edit_original_response(embed=view.get_embed(), view=view)

    async def handle_artist_interaction(self, interaction: discord.Interaction, artist:str):
        await interaction.response.defer()

        tracks = constants.get_jam_tracks()
        if not tracks:
            await interaction.response.send_message(embed=constants.common_error_embed('Could not get tracks'), ephemeral=True)
            return
        
        track_list = self.sort_track_list(tracks)
        matched = []

        for track in track_list:            
            if artist in track['track']['an'].lower():
                matched.append(track)
            # Use fuzzy matching for close but not exact matches
            elif any(difflib.get_close_matches(artist, [track['track']['an'].lower()], n=1, cutoff=0.7)):
                matched.append(track)

        total_tracks = len(matched)
        title = f"Filtered tracks for {artist} (Total: {total_tracks})"

        embeds = self.create_track_embeds(matched, title)
        view = constants.PaginatorView(embeds, interaction.user.id)
        view.message = await interaction.edit_original_response(embed=view.get_embed(), view=view)