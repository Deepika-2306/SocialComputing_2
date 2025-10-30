import sys
import os
import heapq
import itertools
from collections import deque

def read_human_actions(filename):
    instructions = []
    human_actions = []

    # Open the human actions file and read line by line
    with open(filename, 'r') as file:
        for line in file:
            line = line.strip()

            # Only lines starting with 'Instruction:' are for AI
            if line.startswith('Instruction:'):
                instructions.append(line)
            else:
                # Store all human actions as well
                human_actions.append(line)

    return instructions, human_actions

def read_grid_configuration(filename):
    grid = []
    ai_position = None
    human_position = None
    gems = []
    doors = {}

    # Open the grid file and read line by line
    with open(filename, 'r') as file:
        for row_index, line in enumerate(file):
            # Strip newlines and store in the grid list
            stripped_line = line.strip()
            grid.append(stripped_line)

            # Find the initial position of AI ('m') and human ('h')
            if 'm' in stripped_line:
                ai_position = (row_index, stripped_line.index('m'))
            if 'h' in stripped_line:
                human_position = (row_index, stripped_line.index('h'))

            # Find all gem positions ('g' or 'G')
            for col_index, char in enumerate(stripped_line):
                if char in ['g', 'G']:
                    gems.append((row_index, col_index))
                # Find all doors ('R', 'B', 'Y')
                elif char in ['R', 'B', 'Y']:
                    if char not in doors:
                        doors[char] = []
                    doors[char].append((row_index, col_index))
    return grid, ai_position, human_position, gems, doors

def get_final_human_position(human_actions, initial_position):
    position = list(initial_position)
    
    # Iterate over human actions to update the position
    for action in human_actions:
        if action.startswith("Move"):
            direction = action.split()[-1]
            if direction == "UP":
                position[0] -= 1
            elif direction == "DOWN":
                position[0] += 1
            elif direction == "LEFT":
                position[1] -= 1
            elif direction == "RIGHT":
                position[1] += 1

    return tuple(position)

def determine_target_gem(final_human_position, instructions, gems, target_door):
    # Determine the direction of the target door relative to the human
    target_gem = None
    min_distance = float('inf')

    if not target_door:
        return None

    human_row, human_col = final_human_position
    door_row, door_col = target_door

    # Determine direction to search for gems based on door position relative to the human
    if door_col <= human_col:  # Door is to the left or at the same column as human
        for gem in gems:
            if gem[1] <= door_col:  # Gem must be to the left or at the same column as the door
                distance = abs(door_row - gem[0]) + abs(door_col - gem[1])
                if distance < min_distance:
                    min_distance = distance
                    target_gem = gem
    elif door_col >= human_col:  # Door is to the right or at the same column as human
        for gem in gems:
            if gem[1] >= door_col:  # Gem must be to the right or at the same column as the door
                distance = abs(door_row - gem[0]) + abs(door_col - gem[1])
                if distance < min_distance:
                    min_distance = distance
                    target_gem = gem
    elif door_row <= human_row:  # Door is above or at the same row as human
        for gem in gems:
            if gem[0] <= door_row:  # Gem must be above or at the same row as the door
                distance = abs(door_row - gem[0]) + abs(door_col - gem[1])
                if distance < min_distance:
                    min_distance = distance
                    target_gem = gem
    elif door_row >= human_row:  # Door is below or at the same row as human
        for gem in gems:
            if gem[0] >= door_row:  # Gem must be below or at the same row as the door
                distance = abs(door_row - gem[0]) + abs(door_col - gem[1])
                if distance < min_distance:
                    min_distance = distance
                    target_gem = gem

    return target_gem

def find_target_door(instructions, doors, final_human_position):
    target_door = None
    min_distance = float('inf')
    door_color = None

    # Determine if a specific color is mentioned in the instructions
    for instruction in instructions:
        if "yellow" in instruction.lower():
            door_color = 'Y'
        elif "red" in instruction.lower():
            door_color = 'R'
        elif "blue" in instruction.lower():
            door_color = 'B'
        elif "this" in instruction.lower():
            door_color = None
        else:
            continue

    # If a specific color is mentioned, find the nearest door of that color
    if door_color:
        for door_position in doors.get(door_color, []):
            distance = abs(final_human_position[0] - door_position[0]) + abs(final_human_position[1] - door_position[1])
            if distance < min_distance:
                min_distance = distance
                target_door = door_position
    else:
        # If 'this' is mentioned or no specific color is mentioned, find the nearest door of any color
        for color in ['Y', 'R', 'B']:
            for door_position in doors.get(color, []):
                distance = abs(final_human_position[0] - door_position[0]) + abs(final_human_position[1] - door_position[1])
                if distance < min_distance:
                    min_distance = distance
                    target_door = door_position
    
    return target_door

def find_gems_after_door(target_door, gems):
    accessible_gems = []
    for gem in gems:
        # Check if the gem is on the other side of the door (simplified logic)
        if (gem[0] > target_door[0]) or (gem[1] > target_door[1]):
            accessible_gems.append(gem)
    return accessible_gems

def astar_path(grid, start, goal):
    rows, cols = len(grid), len(grid[0])
    open_set = []
    heapq.heappush(open_set, (0, start))
    came_from = {}
    g_score = {start: 0}
    f_score = {start: heuristic(start, goal)}

    while open_set:
        _, current = heapq.heappop(open_set)

        if current == goal:
            return reconstruct_path(came_from, current)

        for neighbor in get_neighbors(current, rows, cols, grid):
            tentative_g_score = g_score[current] + 1

            if neighbor not in g_score or tentative_g_score < g_score[neighbor]:
                came_from[neighbor] = current
                g_score[neighbor] = tentative_g_score
                f_score[neighbor] = tentative_g_score + heuristic(neighbor, goal)
                heapq.heappush(open_set, (f_score[neighbor], neighbor))

    return [] 

def get_required_keys(path, grid, instructions):
    required_keys = [grid[target_door[0]][target_door[1]].lower()] # type: ignore
    # Add keys based on doors along the path
    for position in path:
        row, col = position
        if grid[row][col] in ['R', 'B', 'Y'] :
            required_keys.append(grid[row][col].lower())
    return required_keys

def heuristic(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])

def get_neighbors(position, rows, cols, grid):
    row, col = position
    neighbors = []
    for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
        new_row, new_col = row + dr, col + dc
        if 0 <= new_row < rows and 0 <= new_col < cols and grid[new_row][new_col] != 'W':
            neighbors.append((new_row, new_col))
    return neighbors

def reconstruct_path(came_from, current):
    path = []
    while current in came_from:
        path.append(current)
        current = came_from[current]
    path.reverse()
    return path

def bfs_find_paths_with_key_usage(grid, start, required_keys, final_human_position, target_door_position):
    rows, cols = len(grid), len(grid[0])
    directions = [(-1, 0, "UP"), (0, -1, "LEFT"), (1, 0, "DOWN"), (0, 1, "RIGHT")]  # UP, DOWN, LEFT, RIGHT
    
    # Initialize grid as a list of lists if not already
    modifiable_grid = [list(row) for row in grid]

    # Create a dictionary to count the required number of each key
    required_key_counts = {key: required_keys.count(key) for key in required_keys}

    queue = deque([(start, ["My_position (" + str(start[0]) + ", " + str(start[1]) + ")"], {}, modifiable_grid, False)])
    visited = set()
    visited.add((start, frozenset(map(tuple, modifiable_grid)), False))

    while queue:
        current_position, path, available_keys, current_grid, moving_to_human  = queue.popleft()
        row, col = current_position

         # Check if all required keys are collected and it's time to move to human
        if all(available_keys.get(key, 0) >= count for key, count in required_key_counts.items()) and not moving_to_human:
            path.append("Locate_human: (" + str(final_human_position[0]) + ", " + str(final_human_position[1]) + ")")
            path.append("Move_to_Human:")
            moving_to_human = True  # Start moving towards the human

        # Target door handling
        if current_position == target_door_position:
            door_color = "RED" if grid[row][col] == 'R' else "BLUE" if grid[row][col] == 'B' else "YELLOW"
            if any(available_keys.get(key.lower(), 0) > 0 for key in required_keys):
                path.append("Unlock_"+ door_color +"_door")
                if all(available_keys.get(key, 0) >= count for key, count in required_key_counts.items()):
                    print_output(path)
                    return 

        color_map = {'r': 'RED', 'b': 'BLUE', 'y': 'YELLOW'}
        if current_position == final_human_position and all(available_keys.get(key, 0) >= count for key, count in required_key_counts.items()):
            path += ["Drop_" + color_map[key] + "_key" for key, count in required_key_counts.items() for _ in range(count)]
            print_output(path)
            return

        for dr, dc, direction_name in directions:
            new_row, new_col = row + dr, col + dc
            if 0 <= new_row < rows and 0 <= new_col < cols and current_grid[new_row][new_col] != 'W':
                new_position = (new_row, new_col)
                new_path = path + [direction_name + " (" + str(new_row) + ", " + str(new_col) + ")"]
                new_available_keys = available_keys.copy()
                new_grid = [list(row) for row in current_grid]  # copy of the grid for the new path

                cell_value = new_grid[new_row][new_col]

                if cell_value in ['r', 'b', 'y']:  # Assuming these are your key types
                    key_color = "RED" if 'r' == cell_value else "BLUE" if 'b' == cell_value else "YELLOW"
                    new_available_keys[cell_value] = new_available_keys.get(cell_value, 0) + 1
                    new_grid[new_row][new_col] = '.'  # Remove the key from the grid
                    new_path.append("Pick_up_" + key_color + "_key")

                elif cell_value in ['R', 'B', 'Y'] and new_position != target_door_position:  # It's a door
                    door_color = cell_value.lower()
                    if new_available_keys.get(door_color, 0) > 0 and door_color not in required_keys:
                        new_available_keys[door_color] -= 1
                        door_color = "RED" if 'R' == cell_value else "BLUE" if 'B' == cell_value else "YELLOW"
                        new_path.append("Unlock_" + door_color + "_door")
                    else:
                        continue  # Skip unlocking this door to preserve required key

                new_state = (new_position, frozenset(new_available_keys.items()), tuple(map(tuple, new_grid)), moving_to_human)
                if new_state not in visited:
                    visited.add(new_state)
                    queue.append((new_position, new_path, new_available_keys, new_grid, moving_to_human))

def print_output(path):
    for i in path:
        print(i)

def main():
    if len(sys.argv) != 3:
        print("Usage: python3 p2.py <grid filename> <human actions filename>")
        return

    grid_filename = sys.argv[1]
    human_actions_filename = sys.argv[2]

    instructions, human_actions = read_human_actions(human_actions_filename)
    grid, ai_position, initial_human_position, gems, doors = read_grid_configuration(grid_filename)

    final_human_position = get_final_human_position(human_actions, initial_human_position)

    target_door = find_target_door(instructions, doors, final_human_position)

    target_gem = determine_target_gem(final_human_position, instructions, gems, target_door)

    accessible_gems = find_gems_after_door(target_door, gems) if target_door else []

    path_to_gem = astar_path(grid, target_door, target_gem) if target_door and target_gem else []

    required_keys = get_required_keys(path_to_gem, grid, instructions)

    # Determine the output filename and directory
    grid_file_index = os.path.splitext(os.path.basename(grid_filename))[0].split('_')[-1]
    result_filename = f'Results/{grid_file_index}_result.txt'

    # Ensure the 'Results' directory exists
    if not os.path.exists('Results'):
        os.makedirs('Results')

    with open(result_filename, 'w') as file:
        file.write(f"Initial AI Position: {ai_position}\n")
        file.write(f"Initial Human Position: {initial_human_position}\n")
        file.write(f"Final Human Position: {final_human_position}\n")
        file.write(f"Gem Positions: {gems}\n")
        # Continue to output other results as neede
    result_filename = f"Results/{os.path.basename(grid_filename).split('_')[0]}_result.txt"
    with open(result_filename, 'w') as file:
        file.write(f"AI Position: {ai_position}\n")
        file.write(f"Human Actions: {human_actions}\n")

if __name__ == "__main__":
    main()