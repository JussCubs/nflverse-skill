#!/usr/bin/env python3
"""
NFL Data CLI - Quick access to any nflverse data.
Usage: python3 nfl_data.py <command> [options]

Commands:
  pbp          Play-by-play data
  player_stats Player statistics  
  team_stats   Team statistics
  schedules    Game schedules & results
  players      Player info
  rosters      Team rosters
  injuries     Injury reports
  snap_counts  Snap count data
  nextgen      NextGen Stats (passing/rushing/receiving)
  contracts    Contract data
  draft        Draft picks
  combine      Combine results
  depth_charts Depth charts
  trades       Trades
  teams        Team info/logos
  ff_rankings  Fantasy rankings
  ff_opportunity Expected fantasy points
  search       Search for a player across datasets
"""

import argparse
import json
import sys
import nflreadpy as nfl
import polars as pl


def parse_seasons(s):
    """Parse season argument: 'all', single int, or comma-separated."""
    if s is None or s == 'current':
        return None
    if s == 'all':
        return True
    if ',' in s:
        return [int(x) for x in s.split(',')]
    return int(s)


def df_to_json(df, limit=50):
    """Convert Polars DataFrame to JSON string, limited rows."""
    if limit and df.shape[0] > limit:
        df = df.head(limit)
    # Convert to list of dicts
    records = df.to_dicts()
    return json.dumps(records, indent=2, default=str)


def cmd_pbp(args):
    seasons = parse_seasons(args.seasons)
    df = nfl.load_pbp(seasons)
    
    if args.team:
        df = df.filter((pl.col("posteam") == args.team.upper()) | (pl.col("defteam") == args.team.upper()))
    if args.week:
        df = df.filter(pl.col("week") == args.week)
    if args.player:
        # Search across multiple name columns
        name = args.player.lower()
        df = df.filter(
            pl.col("passer_player_name").str.to_lowercase().str.contains(name) |
            pl.col("rusher_player_name").str.to_lowercase().str.contains(name) |
            pl.col("receiver_player_name").str.to_lowercase().str.contains(name)
        )
    if args.play_type:
        df = df.filter(pl.col("play_type") == args.play_type)
    
    if args.columns:
        cols = [c.strip() for c in args.columns.split(',')]
        df = df.select([c for c in cols if c in df.columns])
    
    print(f"Shape: {df.shape[0]} rows x {df.shape[1]} cols")
    if args.summary:
        # Quick EPA summary
        plays = df.filter(((pl.col("rush") == 1) | (pl.col("pass") == 1)) & pl.col("down").is_not_null())
        print(f"Actual plays: {plays.shape[0]}")
        if "epa" in plays.columns:
            print(f"Mean EPA: {plays['epa'].mean():.4f}")
    else:
        print(df_to_json(df, args.limit))


def cmd_player_stats(args):
    seasons = parse_seasons(args.seasons)
    level = args.level or "week"
    df = nfl.load_player_stats(seasons, summary_level=level)
    
    if args.player:
        name = args.player.lower()
        df = df.filter(pl.col("player_display_name").str.to_lowercase().str.contains(name))
    if args.position:
        df = df.filter(pl.col("position") == args.position.upper())
    if args.team:
        df = df.filter(pl.col("recent_team") == args.team.upper())
    if args.week:
        df = df.filter(pl.col("week") == args.week)
    
    print(f"Shape: {df.shape[0]} rows x {df.shape[1]} cols")
    print(df_to_json(df, args.limit))


def cmd_team_stats(args):
    seasons = parse_seasons(args.seasons)
    level = args.level or "week"
    df = nfl.load_team_stats(seasons, summary_level=level)
    
    if args.team:
        df = df.filter(pl.col("team") == args.team.upper())
    if args.week:
        df = df.filter(pl.col("week") == args.week)
    
    print(f"Shape: {df.shape[0]} rows x {df.shape[1]} cols")
    print(df_to_json(df, args.limit))


def cmd_schedules(args):
    seasons = parse_seasons(args.seasons)
    df = nfl.load_schedules(seasons)
    
    if args.team:
        t = args.team.upper()
        df = df.filter((pl.col("home_team") == t) | (pl.col("away_team") == t))
    if args.week:
        df = df.filter(pl.col("week") == args.week)
    
    print(f"Shape: {df.shape[0]} rows x {df.shape[1]} cols")
    print(df_to_json(df, args.limit))


def cmd_players(args):
    df = nfl.load_players()
    if args.player:
        name = args.player.lower()
        df = df.filter(pl.col("display_name").str.to_lowercase().str.contains(name))
    if args.position:
        df = df.filter(pl.col("position") == args.position.upper())
    if args.team:
        df = df.filter(pl.col("team_abbr") == args.team.upper())
    
    print(f"Shape: {df.shape[0]} rows x {df.shape[1]} cols")
    print(df_to_json(df, args.limit))


def cmd_injuries(args):
    seasons = parse_seasons(args.seasons)
    df = nfl.load_injuries(seasons)
    
    if args.team:
        df = df.filter(pl.col("team") == args.team.upper())
    if args.player:
        name = args.player.lower()
        name_cols = [c for c in df.columns if "name" in c.lower()]
        if name_cols:
            df = df.filter(pl.col(name_cols[0]).str.to_lowercase().str.contains(name))
    if args.week:
        df = df.filter(pl.col("week") == args.week)
    
    print(f"Shape: {df.shape[0]} rows x {df.shape[1]} cols")
    print(df_to_json(df, args.limit))


def cmd_snap_counts(args):
    seasons = parse_seasons(args.seasons)
    df = nfl.load_snap_counts(seasons)
    
    if args.player:
        name = args.player.lower()
        df = df.filter(pl.col("player").str.to_lowercase().str.contains(name))
    if args.team:
        df = df.filter(pl.col("team") == args.team.upper())
    if args.week:
        df = df.filter(pl.col("week") == args.week)
    
    print(f"Shape: {df.shape[0]} rows x {df.shape[1]} cols")
    print(df_to_json(df, args.limit))


def cmd_nextgen(args):
    stat_type = args.type or "passing"
    seasons = parse_seasons(args.seasons)
    df = nfl.load_nextgen_stats(stat_type, seasons)
    
    if args.player:
        name = args.player.lower()
        name_cols = [c for c in df.columns if "name" in c.lower()]
        if name_cols:
            df = df.filter(pl.col(name_cols[0]).str.to_lowercase().str.contains(name))
    if args.team:
        df = df.filter(pl.col("team_abbr") == args.team.upper())
    if args.week:
        df = df.filter(pl.col("week") == args.week)
    
    print(f"Shape: {df.shape[0]} rows x {df.shape[1]} cols")
    print(df_to_json(df, args.limit))


def cmd_contracts(args):
    df = nfl.load_contracts()
    if args.player:
        name = args.player.lower()
        name_cols = [c for c in df.columns if "name" in c.lower() or "player" in c.lower()]
        if name_cols:
            df = df.filter(pl.col(name_cols[0]).str.to_lowercase().str.contains(name))
    if args.team:
        team_cols = [c for c in df.columns if "team" in c.lower()]
        if team_cols:
            df = df.filter(pl.col(team_cols[0]).str.to_lowercase().str.contains(args.team.lower()))
    
    print(f"Shape: {df.shape[0]} rows x {df.shape[1]} cols")
    print(df_to_json(df, args.limit))


def cmd_rosters(args):
    seasons = parse_seasons(args.seasons)
    df = nfl.load_rosters(seasons)
    if args.team:
        df = df.filter(pl.col("team") == args.team.upper())
    if args.position:
        df = df.filter(pl.col("position") == args.position.upper())
    print(f"Shape: {df.shape[0]} rows x {df.shape[1]} cols")
    print(df_to_json(df, args.limit))


def cmd_draft(args):
    seasons = parse_seasons(args.seasons)
    df = nfl.load_draft_picks(seasons)
    if args.team:
        team_cols = [c for c in df.columns if "team" in c.lower()]
        if team_cols:
            df = df.filter(pl.col(team_cols[0]).str.to_lowercase().str.contains(args.team.lower()))
    print(f"Shape: {df.shape[0]} rows x {df.shape[1]} cols")
    print(df_to_json(df, args.limit))


def cmd_combine(args):
    seasons = parse_seasons(args.seasons)
    df = nfl.load_combine(seasons)
    if args.position:
        pos_cols = [c for c in df.columns if "pos" in c.lower()]
        if pos_cols:
            df = df.filter(pl.col(pos_cols[0]).str.to_lowercase().str.contains(args.position.lower()))
    print(f"Shape: {df.shape[0]} rows x {df.shape[1]} cols")
    print(df_to_json(df, args.limit))


def cmd_depth_charts(args):
    seasons = parse_seasons(args.seasons)
    df = nfl.load_depth_charts(seasons)
    if args.team:
        df = df.filter(pl.col("club_code") == args.team.upper())
    if args.position:
        df = df.filter(pl.col("position") == args.position.upper())
    if args.week:
        df = df.filter(pl.col("week") == args.week)
    print(f"Shape: {df.shape[0]} rows x {df.shape[1]} cols")
    print(df_to_json(df, args.limit))


def cmd_trades(args):
    seasons = parse_seasons(args.seasons)
    df = nfl.load_trades(seasons)
    print(f"Shape: {df.shape[0]} rows x {df.shape[1]} cols")
    print(df_to_json(df, args.limit))


def cmd_teams(args):
    df = nfl.load_teams()
    if args.team:
        df = df.filter(pl.col("team_abbr") == args.team.upper())
    print(df_to_json(df, args.limit))


def cmd_ff_rankings(args):
    df = nfl.load_ff_rankings()
    if args.position:
        pos_cols = [c for c in df.columns if "pos" in c.lower()]
        if pos_cols:
            df = df.filter(pl.col(pos_cols[0]).str.to_lowercase().str.contains(args.position.lower()))
    print(f"Shape: {df.shape[0]} rows x {df.shape[1]} cols")
    print(df_to_json(df, args.limit))


def cmd_ff_opportunity(args):
    seasons = parse_seasons(args.seasons)
    df = nfl.load_ff_opportunity(seasons)
    if args.player:
        name = args.player.lower()
        name_cols = [c for c in df.columns if "name" in c.lower()]
        if name_cols:
            df = df.filter(pl.col(name_cols[0]).str.to_lowercase().str.contains(name))
    print(f"Shape: {df.shape[0]} rows x {df.shape[1]} cols")
    print(df_to_json(df, args.limit))


def cmd_search(args):
    """Search for a player across multiple datasets."""
    name = args.player.lower()
    print(f"Searching for '{args.player}'...\n")
    
    # Player info
    try:
        players = nfl.load_players()
        found = players.filter(pl.col("display_name").str.to_lowercase().str.contains(name))
        if found.shape[0] > 0:
            print(f"=== Player Info ({found.shape[0]} matches) ===")
            print(df_to_json(found, 5))
    except Exception as e:
        print(f"Player info error: {e}")
    
    # Current season stats
    try:
        stats = nfl.load_player_stats(summary_level="reg")
        found = stats.filter(pl.col("player_display_name").str.to_lowercase().str.contains(name))
        if found.shape[0] > 0:
            print(f"\n=== Season Stats ({found.shape[0]} matches) ===")
            print(df_to_json(found, 5))
    except Exception as e:
        print(f"Stats error: {e}")
    
    # Injuries
    try:
        injuries = nfl.load_injuries()
        name_cols = [c for c in injuries.columns if "name" in c.lower()]
        if name_cols:
            found = injuries.filter(pl.col(name_cols[0]).str.to_lowercase().str.contains(name))
            if found.shape[0] > 0:
                print(f"\n=== Injuries ({found.shape[0]} reports) ===")
                print(df_to_json(found, 10))
    except Exception as e:
        print(f"Injuries error: {e}")


def main():
    parser = argparse.ArgumentParser(description="NFL Data CLI via nflreadpy")
    parser.add_argument("--limit", "-l", type=int, default=50, help="Max rows to display")
    
    sub = parser.add_subparsers(dest="command")
    
    # Common args helper
    def add_common(p):
        p.add_argument("--seasons", "-s", help="Season(s): current, all, 2024, or 2023,2024")
        p.add_argument("--team", "-t", help="Team abbreviation (e.g. KC, BUF)")
        p.add_argument("--player", "-p", help="Player name search")
        p.add_argument("--week", "-w", type=int, help="Week number")
        p.add_argument("--position", help="Position filter (QB, RB, WR, etc)")
    
    # PBP
    p = sub.add_parser("pbp")
    add_common(p)
    p.add_argument("--play_type", help="Filter play type")
    p.add_argument("--columns", "-c", help="Comma-separated column names")
    p.add_argument("--summary", action="store_true", help="Show EPA summary only")
    
    # Player stats
    p = sub.add_parser("player_stats")
    add_common(p)
    p.add_argument("--level", choices=["week", "reg", "post", "reg+post"], default="week")
    
    # Team stats
    p = sub.add_parser("team_stats")
    add_common(p)
    p.add_argument("--level", choices=["week", "reg", "post", "reg+post"], default="week")
    
    # Schedules
    p = sub.add_parser("schedules")
    add_common(p)
    
    # Players
    p = sub.add_parser("players")
    add_common(p)
    
    # Injuries
    p = sub.add_parser("injuries")
    add_common(p)
    
    # Snap counts
    p = sub.add_parser("snap_counts")
    add_common(p)
    
    # NextGen
    p = sub.add_parser("nextgen")
    add_common(p)
    p.add_argument("--type", choices=["passing", "rushing", "receiving"], default="passing")
    
    # Contracts
    p = sub.add_parser("contracts")
    add_common(p)
    
    # Rosters
    p = sub.add_parser("rosters")
    add_common(p)
    
    # Draft
    p = sub.add_parser("draft")
    add_common(p)
    
    # Combine
    p = sub.add_parser("combine")
    add_common(p)
    
    # Depth charts
    p = sub.add_parser("depth_charts")
    add_common(p)
    
    # Trades
    p = sub.add_parser("trades")
    add_common(p)
    
    # Teams
    p = sub.add_parser("teams")
    add_common(p)
    
    # FF Rankings
    p = sub.add_parser("ff_rankings")
    add_common(p)
    
    # FF Opportunity
    p = sub.add_parser("ff_opportunity")
    add_common(p)
    
    # Search
    p = sub.add_parser("search")
    p.add_argument("--player", "-p", required=True, help="Player name to search")
    
    args = parser.parse_args()
    
    commands = {
        "pbp": cmd_pbp, "player_stats": cmd_player_stats, "team_stats": cmd_team_stats,
        "schedules": cmd_schedules, "players": cmd_players, "injuries": cmd_injuries,
        "snap_counts": cmd_snap_counts, "nextgen": cmd_nextgen, "contracts": cmd_contracts,
        "rosters": cmd_rosters, "draft": cmd_draft, "combine": cmd_combine,
        "depth_charts": cmd_depth_charts, "trades": cmd_trades, "teams": cmd_teams,
        "ff_rankings": cmd_ff_rankings, "ff_opportunity": cmd_ff_opportunity, "search": cmd_search,
    }
    
    if args.command in commands:
        commands[args.command](args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
