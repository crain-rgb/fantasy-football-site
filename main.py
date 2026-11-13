from dataclasses import dataclass
import random
from drafter import (
    route,
    start_server,
    set_site_information,
    Page,
    Header,
    Text,
    Button,
    TextBox,
    SelectBox,
    CheckBox,
    Table,
)
from bakery import assert_equal

max_roster_size = 8
min_roster_size = 2
max_starters = 4

free_agent_pool = [
    ("Josh Allen", "QB", 24.5),
    ("Lamar Jackson", "QB", 23.8),
    ("Christian McCaffrey", "RB", 22.4),
    ("Bijan Robinson", "RB", 18.6),
    ("Justin Jefferson", "WR", 21.2),
    ("Ja'Marr Chase", "WR", 20.8),
    ("CeeDee Lamb", "WR", 19.5),
    ("Travis Kelce", "TE", 15.4),
    ("Sam LaPorta", "TE", 14.1),
    ("Saquon Barkley", "RB", 19.9),
]


@dataclass
class Player:
    """
    This dataclass represents an individual fantasy football player.

    Attributes:
        name (str): The name of the player.
        position (str): The player's football position (QB, RB, WR, or TE).
        week_points (float): The fantasy points scored by the player in a week.
        is_starting (bool): Whether the player is in the active starting lineup.
    """

    name: str
    position: str
    week_points: float
    is_starting: bool


@dataclass
class State:
    """
    This dataclass stores continual state for all routes of the fantasy football app.

    Attributes:
        team_name (str): The user's custom fantasy team name.
        roster (list[Player]): The list of Player instances on the user's team.
        game_week (int): The current week number of the fantasy season.
        total_score (float): Cumulative fantasy points scored across all weeks.
        wins (int): Total number of weekly matchups won.
        losses (int): Total number of weekly matchups lost.
        status_message (str): Feedback message displayed on the current page.
    """

    team_name: str
    roster: list[Player]
    game_week: int
    total_score: float
    wins: int
    losses: int
    status_message: str


def calculate_starter_points(roster: list[Player]) -> float:
    """
    This function adds the weekly fantasy points for all starting players.

    Args:
        roster (list[Player]): The list of Player instances on the team.

    Returns:
        float: The total rounded fantasy points scored by starting players.
    """
    weekly_total = 0.0
    for player in roster:
        if player.is_starting:
            weekly_total += player.week_points
    return round(weekly_total, 1)


def count_starters(roster: list[Player]) -> int:
    """
    This function counts how many players on the roster are currently active starters.

    Args:
        roster (list[Player]): The list of Player instances on the team.

    Returns:
        int: The total number of players with is_starting being True.
    """
    starter_count = 0
    for player in roster:
        if player.is_starting:
            starter_count += 1
    return starter_count


def get_available_free_agents(roster: list[Player]) -> list[str]:
    """
    This function returns the names of free agents who are not already on the user's roster.

    Args:
        roster (list[Player]): The list of Player instances currently rostered.

    Returns:
        list[str]: Names of players in free_agent_pool not on the roster.
    """
    rostered_names = [player.name for player in roster]
    available = []
    for name, _, _ in free_agent_pool:
        if name not in rostered_names:
            available.append(name)
    return available


def randomize_player_scores(roster: list[Player]) -> None:
    """
     This function updates each player's weekly points with a random performance that is realistic.
    Note: This function cannot have fixed unit tests because of random module usage.

    Args:
        roster (list[Player]): The list of Player instances to update.

    Returns:
        None: Changes player week_points attributes in place.
    """
    for player in roster:
        variance = round(random.uniform(-6.0, 8.0), 1)
        new_score = max(1.0, round(player.week_points + variance, 1))
        player.week_points = new_score


@route
def index(state: State) -> Page:
    """
    This function renders Page 1: Home Dashboard displaying team overview and navigation.

    Args:
        state (State): The current application state.

    Returns:
        Page: The rendered Home Dashboard page.
    """
    starter_pts = calculate_starter_points(state.roster)
    return Page(
        state,
        [
            Header(f"Fantasy Manager: {state.team_name}"),
            Text(f"Current Season Week: Week {state.game_week}"),
            Text(f"Season Record: {state.wins} Wins - {state.losses} Losses"),
            Text(f"Cumulative Season Score: {state.total_score:.1f} pts"),
            Text(f"Current Projected Starter Points: {starter_pts:.1f} pts"),
            Text(state.status_message),
            Header("Rename Your Fantasy Team", 3),
            TextBox("new_team_name", state.team_name),
            Button("Save Team Name", update_team_name),
            Header("Navigation", 3),
            Button("Manage Roster & Lineup", view_roster),
            Button("Draft Free Agents", draft_page),
            Button("Play Weekly Matchup", simulate_week),
            Button("League Standings", view_standings),
        ],
    )


@route
def update_team_name(state: State, new_team_name: str) -> Page:
    """
    This function checks and updates the user's fantasy team name.

    Args:
        state (State): The current application state.
        new_team_name (str): The new team name submitted from the TextBox.

    Returns:
        Page: The updated Home Dashboard page.
    """
    cleaned_name = new_team_name.strip()
    if len(cleaned_name) == 0:
        state.status_message = "Error: Team name cannot be empty."
    elif len(cleaned_name) > 30:
        state.status_message = "Error: Team name must be 30 characters or fewer."
    else:
        state.team_name = cleaned_name
        state.status_message = f"Team renamed to '{state.team_name}'!"
    return index(state)


@route
def view_roster(state: State) -> Page:
    """
    This function renders Page 2: Roster View with starter checkboxes and drop controls.

    Args:
        state (State): The current application state.

    Returns:
        Page: The rendered Roster Management page.
    """
    starter_count = count_starters(state.roster)
    roster_rows = [["Player Name", "Position", "Projected Pts", "Starter Status"]]
    checkbox_controls = []
    player_names = []

    for idx, player in enumerate(state.roster):
        status_label = "STARTER" if player.is_starting else "Bench"
        roster_rows.append(
            [player.name, player.position, f"{player.week_points:.1f}", status_label]
        )
        checkbox_controls.append(Text(f"Start {player.name} ({player.position}):"))
        checkbox_controls.append(CheckBox(f"starter_{idx}", player.is_starting))
        player_names.append(player.name)

    content = [
        Header(f"{state.team_name} - Roster Management"),
        Text(
            f"Roster Size: {len(state.roster)}/{max_roster_size} | "
            f"Active Starters: {starter_count}/{max_starters}"
        ),
        Text(state.status_message),
        Table(roster_rows),
        Header("Set Starting Lineup (Max 4 Starters)", 3),
    ]
    content.extend(checkbox_controls)
    content.append(Button("Save Lineup Changes", update_lineup))

    if len(player_names) > 0:
        content.append(Header("Drop a Player", 3))
        content.append(SelectBox("player_to_drop", player_names))
        content.append(Button("Drop Selected Player", drop_player))

    content.append(Button("Back to Home Dashboard", index))
    return Page(state, content)


@route
def update_lineup(
    state: State,
    starter_0: bool = False,
    starter_1: bool = False,
    starter_2: bool = False,
    starter_3: bool = False,
    starter_4: bool = False,
    starter_5: bool = False,
    starter_6: bool = False,
    starter_7: bool = False,
) -> Page:
    """
    This function updates is_starting booleans for each player if within max_starters.

    Args:
        state (State): The current application state.
        starter_0 (bool): CheckBox state for roster index 0.
        starter_1 (bool): CheckBox state for roster index 1.
        starter_2 (bool): CheckBox state for roster index 2.
        starter_3 (bool): CheckBox state for roster index 3.
        starter_4 (bool): CheckBox state for roster index 4.
        starter_5 (bool): CheckBox state for roster index 5.
        starter_6 (bool): CheckBox state for roster index 6.
        starter_7 (bool): CheckBox state for roster index 7.

    Returns:
        Page: The updated Roster Management page.
    """
    selections = [
        starter_0,
        starter_1,
        starter_2,
        starter_3,
        starter_4,
        starter_5,
        starter_6,
        starter_7,
    ]
    active_selections = selections[: len(state.roster)]
    requested_starters = sum(1 for is_checked in active_selections if is_checked)

    if requested_starters > max_starters:
        state.status_message = (
            f"Lineup Error: You selected {requested_starters} starters. "
            f"Maximum allowed is {max_starters}."
        )
    elif requested_starters == 0:
        state.status_message = "Lineup Error: You must have at least 1 starter."
    else:
        for idx, player in enumerate(state.roster):
            player.is_starting = active_selections[idx]
        state.status_message = "Starting lineup updated successfully!"
    return view_roster(state)


@route
def drop_player(state: State, player_to_drop: str) -> Page:
    """
    This functions removes a selected player from the roster if above min_roster_size.

    Args:
        state (State): The current application state.
        player_to_drop (str): The name of the player selected to drop.

    Returns:
        Page: The updated Roster Management page.
    """
    if len(state.roster) <= min_roster_size:
        state.status_message = (
            f"Cannot drop {player_to_drop}: Minimum roster size is "
            f"{min_roster_size} players."
        )
    else:
        updated_roster = []
        removed = False
        for player in state.roster:
            if player.name == player_to_drop and not removed:
                removed = True
            else:
                updated_roster.append(player)
        state.roster = updated_roster
        state.status_message = f"Dropped {player_to_drop} from your roster."
    return view_roster(state)


@route
def draft_page(state: State) -> Page:
    """
    This function renders Page 3: Free Agency / Draft Pool to add new players.

    Args:
        state (State): The current application state.

    Returns:
        Page: The rendered Draft and Free Agency page.
    """
    available_names = get_available_free_agents(state.roster)
    pool_rows = [["Player Name", "Position", "Base Fantasy Pts"]]
    for name, pos, pts in free_agent_pool:
        if name in available_names:
            pool_rows.append([name, pos, f"{pts:.1f}"])

    content = [
        Header("Draft & Free Agency Pool"),
        Text(f"Current Roster Capacity: {len(state.roster)} / {max_roster_size}"),
        Text(state.status_message),
        Table(pool_rows),
    ]

    if len(available_names) > 0:
        content.append(Header("Select Free Agent to Draft", 3))
        content.append(SelectBox("selected_player", available_names))
        content.append(Button("Draft Player to Roster", add_player))
    else:
        content.append(Text("All free agents have been drafted!"))

    content.append(Button("Back to Home Dashboard", index))
    return Page(state, content)


@route
def add_player(state: State, selected_player: str) -> Page:
    """
    This function adds a drafted player to state.roster if below max_roster_size.

    Args:
        state (State): The current application state.
        selected_player (str): The name of the free agent chosen to draft.

    Returns:
        Page: The updated Draft and Free Agency page.
    """
    if len(state.roster) >= max_roster_size:
        state.status_message = (
            f"Roster Full: Drop a player before drafting (Max {max_roster_size})."
        )
    else:
        for name, pos, pts in free_agent_pool:
            if name == selected_player:
                auto_start = count_starters(state.roster) < max_starters
                new_player = Player(name, pos, pts, auto_start)
                state.roster.append(new_player)
                state.status_message = f"Drafted {name} ({pos}) to {state.team_name}!"
                break
    return draft_page(state)


@route
def simulate_week(state: State) -> Page:
    """
    This page renders Page 4: Matchup & Results after simulating a weekly one-versus-one game.
    Note: This function cannot be unit tested because it uses randomization for differnet weekly point values and opponent scoring.

    Args:
        state (State): The current application state.

    Returns:
        Page: The Matchup Results page, or Roster page if no starters are set.
    """
    if count_starters(state.roster) == 0:
        state.status_message = "Cannot play matchup: Set at least 1 starter first!"
        return view_roster(state)

    randomize_player_scores(state.roster)
    user_week_points = calculate_starter_points(state.roster)
    opp_week_points = round(random.uniform(55.0, 95.0), 1)

    if user_week_points > opp_week_points:
        state.wins += 1
        outcome = (
            f"VICTORY! {state.team_name} defeated Rival Squad "
            f"{user_week_points:.1f} to {opp_week_points:.1f}!"
        )
    elif user_week_points < opp_week_points:
        state.losses += 1
        outcome = (
            f"DEFEAT! Rival Squad beat {state.team_name} "
            f"{opp_week_points:.1f} to {user_week_points:.1f}."
        )
    else:
        outcome = (
            f"TIE GAME! Both teams scored {user_week_points:.1f} points."
        )

    played_week = state.game_week
    state.total_score = round(state.total_score + user_week_points, 1)
    state.game_week += 1
    state.status_message = outcome

    breakdown_rows = [["Starter Name", "Position", "Week Points"]]
    for player in state.roster:
        if player.is_starting:
            breakdown_rows.append(
                [player.name, player.position, f"{player.week_points:.1f}"]
            )

    return Page(
        state,
        [
            Header(f"Week {played_week} Matchup Results"),
            Text(outcome),
            Text(f"Your Active Starters Scored: {user_week_points:.1f} pts"),
            Text(f"Opponent Score: {opp_week_points:.1f} pts"),
            Header("Your Starting Lineup Box Score", 3),
            Table(breakdown_rows),
            Button("Simulate Next Week", simulate_week),
            Button("Manage Roster", view_roster),
            Button("View League Standings", view_standings),
            Button("Back to Home Dashboard", index),
        ],
    )


@route
def view_standings(state: State) -> Page:
    """
    This function renders Page 5: League Standings comparing user team against rival teams.

    Args:
        state (State): The current application state.

    Returns:
        Page: The rendered League Standings page.
    """
    total_games = state.wins + state.losses
    win_pct = round((state.wins / total_games) * 100, 1) if total_games > 0 else 0.0

    weeks_elapsed = max(0, state.game_week - 1)
    gridiron_wins = max(0, int(weeks_elapsed * 0.65))
    gridiron_losses = weeks_elapsed - gridiron_wins
    blitz_wins = max(0, int(weeks_elapsed * 0.45))
    blitz_losses = weeks_elapsed - blitz_wins

    gridiron_pct = (
        f"{(gridiron_wins / weeks_elapsed * 100):.1f}%"
        if weeks_elapsed > 0
        else "0.0%"
    )
    blitz_pct = (
        f"{(blitz_wins / weeks_elapsed * 100):.1f}%"
        if weeks_elapsed > 0
        else "0.0%"
    )

    standings_rows = [
        ["Team Name", "Wins", "Losses", "Win %", "Total Points"],
        [
            f"{state.team_name} (You)",
            str(state.wins),
            str(state.losses),
            f"{win_pct:.1f}%",
            f"{state.total_score:.1f}",
        ],
        [
            "Gridiron Giants",
            str(gridiron_wins),
            str(gridiron_losses),
            gridiron_pct,
            f"{weeks_elapsed * 76.4:.1f}",
        ],
        [
            "Sunday Blitzers",
            str(blitz_wins),
            str(blitz_losses),
            blitz_pct,
            f"{weeks_elapsed * 68.2:.1f}",
        ],
    ]

    return Page(
        state,
        [
            Header("Fantasy League Standings"),
            Text(f"Standings Entering Week {state.game_week}"),
            Table(standings_rows),
            Button("Play Next Matchup", simulate_week),
            Button("Back to Home Dashboard", index),
        ],
    )

def run_unit_tests() -> None:
    """
    This function executes unit tests for helper functions and the certain routes.

    Args:
        None

    Returns:
        None
    """
    p1 = Player("Patrick Mahomes", "QB", 24.0, True)
    p2 = Player("Derrick Henry", "RB", 19.5, True)
    p3 = Player("Tyreek Hill", "WR", 21.0, False)

    # Test helper functions
    assert_equal(calculate_starter_points([p1, p2, p3]), 43.5)
    assert_equal(count_starters([p1, p2, p3]), 2)

    # Test update_team_name route
    test_state = State("Blue Hens", [p1, p2, p3], 1, 0, 0, 0.0, "")
    update_team_name(test_state, "Delaware Champions")
    assert_equal(test_state.team_name, "Delaware Champions")

    update_team_name(test_state, "   ")
    assert_equal(test_state.team_name, "Delaware Champions")

    # Test add_player route
    add_player(test_state, "Josh Allen")
    assert_equal(len(test_state.roster), 4)
    assert_equal(test_state.roster[3].name, "Josh Allen")

    # Test update_lineup route
    update_lineup(test_state, True, True, True, False)
    assert_equal(count_starters(test_state.roster), 3)

    # Test drop_player route
    drop_player(test_state, "Josh Allen")
    assert_equal(len(test_state.roster), 3)

    # Test page rendering routes return Page objects
    assert_equal(isinstance(index(test_state), Page), True)
    assert_equal(isinstance(view_roster(test_state), Page), True)
    assert_equal(isinstance(draft_page(test_state), Page), True)
    assert_equal(isinstance(view_standings(test_state), Page), True)

initial_state = State(
    team_name="Blue Hens",
    roster=[
        Player("Patrick Mahomes", "QB", 24.2, True),
        Player("Derrick Henry", "RB", 19.8, True),
        Player("Tyreek Hill", "WR", 21.5, True),
        Player("George Kittle", "TE", 14.6, False),
    ],
    game_week=1,
    total_score=0.0,
    wins=0,
    losses=0,
    status_message="Welcome! Manage your roster, draft players, or simulate Week 1.",
)

run_unit_tests()
start_server(initial_state)
