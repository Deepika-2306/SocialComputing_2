import sys
import heapq
import os
from collections import deque
from contextlib import redirect_stdout

#This function reads the instructions and actions for the human from the file
def read_human_actions(fname):
    instructions = []
    human_actions = []
    with open(fname, 'r') as file:
        for l in file:
            l = l.strip()
            # Considering only lines starting with 'Instruction:' are for AI and adding it to the list
            if l.startswith('Instruction:'):
                instructions.append(l)
            else:
                # Storing all other human actions as well
                human_actions.append(l)

    return instructions, human_actions

#This function reads the grid layout from a file and identify key positions and items
def read_grid_configuration(fname):
    grid = []
    aipos = None
    humanpos = None
    gems = []
    doors = {}
    with open(fname, 'r') as file:
        for ri, line in enumerate(file):
            sline = line.strip()
            grid.append(sline)
            # Finding the initial position of AI and human
            if 'm' in sline:
                aipos = (ri, sline.index('m'))
            if 'h' in sline:
                humanpos = (ri, sline.index('h'))
            # Finding all the gem positions ('g' or 'G')
            for ci, char in enumerate(sline):
                if char in ['g', 'G']:
                    gems.append((ri, ci))
                # Finding all doors ('R', 'B', 'Y')
                elif char in ['R', 'B', 'Y']:
                    if char not in doors:
                        doors[char] = []
                    doors[char].append((ri, ci))
    return grid, aipos, humanpos, gems, doors

#This function calculates the final position of the human based on their actions
def get_final_human_position(humanact, initpos):
    pos = list(initpos)
    # Iterating over human actions to update the position
    for a in humanact:
        if a.startswith("Move"):
            dir = a.split()[-1]
            if dir == "UP":
                pos[0] -= 1
            elif dir == "DOWN":
                pos[0] += 1
            elif dir == "LEFT":
                pos[1] -= 1
            elif dir == "RIGHT":
                pos[1] += 1

    return tuple(pos)

#This function is used to determine which gem the human is intending to collect based on the final human position and the target door
def determine_target_gem(final_humanpos, gems, tdoor):
    # Getting the direction of the target door relative to the human
    tgem = None
    mindist = float('inf')
    if not tdoor:
        return None
    hrow, hcol = final_humanpos
    drow, dcol = tdoor

    # Determining the direction to search for gems based on door position relative to the human
    if dcol <= hcol:  # If door is to the left or at the same column as human
        for gem in gems:
            if gem[1] <= dcol:  # Gem must be to the left or at the same column as the door
                dist = abs(drow - gem[0]) + abs(dcol - gem[1])
                if dist < mindist:
                    mindist = dist
                    tgem = gem
    elif dcol >= hcol:  # If door is to the right or at the same column as human
        for gem in gems:
            if gem[1] >= dcol:  # Gem must be to the right or at the same column as the door
                dist = abs(drow - gem[0]) + abs(dcol - gem[1])
                if dist < mindist:
                    mindist = dist
                    tgem = gem
    elif drow <= hrow:  # If door is above or at the same row as human
        for gem in gems:
            if gem[0] <= drow:  # Gem must be above or at the same row as the door
                dist = abs(drow - gem[0]) + abs(dcol - gem[1])
                if dist < mindist:
                    mindist = dist
                    tgem = gem
    elif drow >= hrow:  # If door is below or at the same row as human
        for gem in gems:
            if gem[0] >= drow:  # Gem must be below or at the same row as the door
                dist = abs(drow - gem[0]) + abs(dcol - gem[1])
                if dist < mindist:
                    mindist = dist
                    tgem = gem

    return tgem

#This function determines the target door that human would want to unlock in order to collect a gem
def find_target_door(instructions, doors, final_humanpos):
    tdoor = None
    mindist = float('inf')
    dcolor = None
    # checking if a specific color is mentioned in the instructions
    for instruction in instructions:
        if "yellow" in instruction.lower():
            dcolor = 'Y'
        elif "red" in instruction.lower():
            dcolor = 'R'
        elif "blue" in instruction.lower():
            dcolor = 'B'
        elif "this" in instruction.lower():
            dcolor = None
        else:
            continue
    # If a specific color is mentioned, we find the nearest door of that color to the final human position
    if dcolor:
        for dpos in doors.get(dcolor, []):
            distance = abs(final_humanpos[0] - dpos[0]) + abs(final_humanpos[1] - dpos[1])
            if distance < mindist:
                mindist = distance
                tdoor = dpos
    else:
        # If 'this' is mentioned or no specific color is mentioned, we find the nearest door of any color to the final human position
        for color in ['Y', 'R', 'B']:
            for dpos in doors.get(color, []):
                distance = abs(final_humanpos[0] - dpos[0]) + abs(final_humanpos[1] - dpos[1])
                if distance < mindist:
                    mindist = distance
                    tdoor = dpos
    return tdoor

#This function identifies all the gems that are accessible after the target door is opened
def find_gems_after_door(tdoor, gems):
    accgems = []
    for gem in gems:
        # Checking if the gem is on the other side of the door
        if (gem[0] > tdoor[0]) or (gem[1] > tdoor[1]):
            accgems.append(gem)
    return accgems

#Using the A* algorithm to find the path that human would choose to collect the gem from the target door
def astar_path(grid, start, goal):
    rows, cols = len(grid), len(grid[0])
    oset = []
    heapq.heappush(oset, (0, start))
    cfrom = {}
    g_score = {start: 0}
    f_score = {start: heuristic(start, goal)}
    while oset:
        _, curr = heapq.heappop(oset)
        if curr == goal:
            return reconstruct_path(cfrom, curr)
        #Exploring each accessible neighbor of the current position
        for neigh in get_neighbors(curr, rows, cols, grid):
            tg_score = g_score[curr] + 1
            #If this neighbor has not been visited or a shorter path to this neighbor has been found
            if neigh not in g_score or tg_score < g_score[neigh]:
                cfrom[neigh] = curr
                g_score[neigh] = tg_score
                f_score[neigh] = tg_score + heuristic(neigh, goal)
                heapq.heappush(oset, (f_score[neigh], neigh))
    return [] 

#This function give the list of keys the human would need to collect the target gem intended and helps AI understand the required gems to collect
def get_required_keys(path, grid):
    reqkeys = [grid[tdoor[0]][tdoor[1]].lower()]
    # Adding keys based on doors along the path
    for pos in path:
        row, col = pos
        if grid[row][col] in ['R', 'B', 'Y'] :
            reqkeys.append(grid[row][col].lower())
    return reqkeys

#Heuristic calculation for A* algorithm (Manhattan distance)
def heuristic(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])

# This function gets all valid neighboring cells for a given position in the grid
def get_neighbors(pos, rows, cols, grid):
    row, col = pos
    neigh = []
    for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
        new_row, new_col = row + dr, col + dc
        if 0 <= new_row < rows and 0 <= new_col < cols and grid[new_row][new_col] != 'W':
            neigh.append((new_row, new_col))
    return neigh

#This function reconstructs the path as determined by the A* algorithm
def reconstruct_path(cfrom, curr):
    path = []
    while curr in cfrom:
        path.append(curr)
        curr = cfrom[curr]
    path.reverse() # Reverses the path to start from the beginning
    return path

#This function performs BFS algorithm to find paths AI has to take to collect the required keys and reach the goal
def bfs_find_paths_with_key_usage(grid, start, reqkeys, final_humanpos, target_door_position):
    rows, cols = len(grid), len(grid[0])
    directions = [(-1, 0, "UP"), (0, -1, "LEFT"), (1, 0, "DOWN"), (0, 1, "RIGHT")]  # UP, DOWN, LEFT, RIGHT
    # Converting each string row in the grid to a list
    modifiable_grid = [list(row) for row in grid]
    # Counting the occurrence of each key required for unlocking doors
    required_key_counts = {key: reqkeys.count(key) for key in reqkeys}

    queue = deque([(start, ["My_position (" + str(start[0]) + ", " + str(start[1]) + ")"], {}, modifiable_grid, False)])
    # Maintaining a set of visited states to avoid revisiting and potential loops
    visited = set()
    visited.add((start, frozenset(map(tuple, modifiable_grid)), False))

    while queue:
        current_position, path, available_keys, current_grid, moving_to_human  = queue.popleft()
        row, col = current_position
         # Checking if all required keys are collected and it's time to move to human at his final position
        if all(available_keys.get(key, 0) >= count for key, count in required_key_counts.items()) and not moving_to_human:
            path.append("Locate_human: (" + str(final_humanpos[0]) + ", " + str(final_humanpos[1]) + ")")
            path.append("Move_to_Human:")
            moving_to_human = True  # Start moving towards the human

        # Handling the case where if AI reaches the target door, it unlock's it directly
        if current_position == target_door_position:
            dcolor = "RED" if grid[row][col] == 'R' else "BLUE" if grid[row][col] == 'B' else "YELLOW"
            if any(available_keys.get(key.lower(), 0) > 0 for key in reqkeys):
                path.append("Unlock_"+ dcolor +"_door")
                if all(available_keys.get(key, 0) >= count for key, count in required_key_counts.items()):
                    print_output(path)
                    return 
        # Once all the required keys are collected, it drops keys at the final human position 
        color_map = {'r': 'RED', 'b': 'BLUE', 'y': 'YELLOW'}
        if current_position == final_humanpos and all(available_keys.get(key, 0) >= count for key, count in required_key_counts.items()):
            path += ["Drop_" + color_map[key] + "_key" for key, count in required_key_counts.items() for _ in range(count)]
            print_output(path)
            return
        # Exploring all the valid neighboring positions
        for dr, dc, direction_name in directions:
            new_row, new_col = row + dr, col + dc
            if 0 <= new_row < rows and 0 <= new_col < cols and current_grid[new_row][new_col] != 'W':
                new_position = (new_row, new_col)
                new_path = path + [direction_name + " (" + str(new_row) + ", " + str(new_col) + ")"]
                new_available_keys = available_keys.copy()
                new_grid = [list(row) for row in current_grid]  # creating a copy of the grid for the new path

                cell_value = new_grid[new_row][new_col]
                 # If a key is found at the new position, update the keys collection
                if cell_value in ['r', 'b', 'y']: 
                    key_color = "RED" if 'r' == cell_value else "BLUE" if 'b' == cell_value else "YELLOW"
                    new_available_keys[cell_value] = new_available_keys.get(cell_value, 0) + 1
                    new_grid[new_row][new_col] = '.'  # Mark the key as collected and remove the key from the grid
                    new_path.append("Pick_up_" + key_color + "_key")
                 # Handling doors, ensuring keys are not used unless necessary
                elif cell_value in ['R', 'B', 'Y'] and new_position != target_door_position:  # It's a door
                    dcolor = cell_value.lower()
                    if new_available_keys.get(dcolor, 0) > 0 and dcolor not in reqkeys:
                        new_available_keys[dcolor] -= 1
                        dcolor = "RED" if 'R' == cell_value else "BLUE" if 'B' == cell_value else "YELLOW"
                        new_path.append("Unlock_" + dcolor + "_door")
                    else:
                        continue  # Skip unlocking this door to preserve required key
                # Adding the new state to the queue if it hasn't been visited yet
                new_state = (new_position, frozenset(new_available_keys.items()), tuple(map(tuple, new_grid)), moving_to_human)
                if new_state not in visited:
                    visited.add(new_state)
                    queue.append((new_position, new_path, new_available_keys, new_grid, moving_to_human))

# This function Outputs the path found by the BFS search algorithm
def print_output(path):
    for i in path:
        print(i)

if __name__ == "__main__":

    if len(sys.argv) != 3:
        print("Usage: python3 p2.py <grid filename> <human actions filename>")

    grid_filename = sys.argv[1]
    human_actions_filename = sys.argv[2]

    instructions, human_actions = read_human_actions(human_actions_filename)
    grid, aipos, initial_human_position, gems, doors = read_grid_configuration(grid_filename)

    final_humanpos = get_final_human_position(human_actions, initial_human_position)

    tdoor = find_target_door(instructions, doors, final_humanpos)

    tgem = determine_target_gem(final_humanpos, gems, tdoor)

    accessible_gems = find_gems_after_door(tdoor, gems) if tdoor else []

    path_to_gem = astar_path(grid, tdoor, tgem) if tdoor and tgem else []

    reqkeys = get_required_keys(path_to_gem, grid)

    results_directory = 'Results'
    base_filename = os.path.basename(grid_filename)
    result_filename = os.path.join(results_directory, base_filename.replace("grid", "result"))

    if not os.path.exists(results_directory):
        os.makedirs(results_directory)

    with open(result_filename, 'w') as file:
        with redirect_stdout(file):
            optimal_path = bfs_find_paths_with_key_usage(grid, aipos, reqkeys, final_humanpos, tdoor)