import heapq
import sys
from itertools import permutations

# Helper function for reading the grid file
def read_grid(filename):
    with open(filename, 'r') as f:
        grid = [list(line.strip()) for line in f.readlines()]
    return grid

# Helper function for reading the human actions file
def read_human_actions(filename):
    with open(filename, 'r') as f:
        actions = [line.strip() for line in f.readlines()]
    return actions

# Define the directions for movement
directions = {
    'UP': (-1, 0),
    'DOWN': (1, 0),
    'LEFT': (0, -1),
    'RIGHT': (0, 1)
}

# A* pathfinding algorithm
def a_star_search(grid, start, goal):
    rows, cols = len(grid), len(grid[0])
    open_set = []
    heapq.heappush(open_set, (0, start))
    came_from = {}
    g_score = {start: 0}
    f_score = {start: heuristic(start, goal)}
    
    while open_set:
        current = heapq.heappop(open_set)[1]
        if current == goal:
            return reconstruct_path(came_from, current)
        
        for direction in directions.values():
            neighbor = (current[0] + direction[0], current[1] + direction[1])
            if 0 <= neighbor[0] < rows and 0 <= neighbor[1] < cols and grid[neighbor[0]][neighbor[1]] != 'W':
                tentative_g_score = g_score[current] + 1
                if tentative_g_score < g_score.get(neighbor, float('inf')):
                    came_from[neighbor] = current
                    g_score[neighbor] = tentative_g_score
                    f_score[neighbor] = g_score[neighbor] + heuristic(neighbor, goal)
                    heapq.heappush(open_set, (f_score[neighbor], neighbor))
    
    return []

# Heuristic function (Manhattan distance)
def heuristic(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])

# Reconstruct the path from the A* search
def reconstruct_path(came_from, current):
    total_path = [current]
    while current in came_from:
        current = came_from[current]
        total_path.append(current)
    return total_path[::-1]

# Translate the movements into UP, DOWN, LEFT, RIGHT
def translate_movement(previous, current):
    if current[0] < previous[0]:
        return 'UP'
    elif current[0] > previous[0]:
        return 'DOWN'
    elif current[1] < previous[1]:
        return 'LEFT'
    elif current[1] > previous[1]:
        return 'RIGHT'

# Execute the actions based on human instructions
def execute_actions(grid, actions, result_filename):
    # Find the initial position of the human ('h') and player ('m')
    human_pos = None
    player_pos = None
    
    for i in range(len(grid)):
        for j in range(len(grid[0])):
            if grid[i][j] == 'h':
                human_pos = (i, j)
            elif grid[i][j] == 'm':
                player_pos = (i, j)

    result = []
    result.append(f"My_position {player_pos}")

    if human_pos is None or player_pos is None:
        result.append("Error: Human or player position not found!")
        write_result(result_filename, result)
        return

    # Process all human movements first and store instructions
    instructions = []
    for action in actions:
        if action.startswith("Move"):
            direction = action.split()[1]
            human_pos = move_human(human_pos, direction)
            result.append(f"Human moved {direction} to {human_pos}")
        elif action.startswith("Instruction"):
            instructions.append(action)
            result.append(f"Stored instruction: {action}")

    # Handle instructions after processing all movements
    for instruction in instructions:
        if "yellow" in instruction:
            # Handle request for the yellow key
            player_pos = handle_key_instruction(grid, player_pos, human_pos, 'Y', 'y', 'yellow', result)
        elif "red" in instruction:
            # Handle request for the red key
            player_pos = handle_multiple_keys(grid, player_pos, human_pos, 'R', result)
        elif "blue" in instruction:
            # Handle request for the blue key
            player_pos = handle_key_instruction(grid, player_pos, human_pos, 'B', 'b', 'blue', result)

    write_result(result_filename, result)

# Move the human's position based on the direction
def move_human(human_pos, direction):
    move = directions[direction]
    new_human_pos = (human_pos[0] + move[0], human_pos[1] + move[1])
    return new_human_pos

# Handle the instruction for collecting a key and helping human
def handle_key_instruction(grid, player_pos, human_pos, door_symbol, key_symbol, key_name, result):
    result.append(f"Human requests a {key_name} key.")
    
    # Locate all doors and identify all gems
    door_positions = []
    gem_positions = []
    required_keys = set()
    
    for i in range(len(grid)):
        for j in range(len(grid[0])):
            if grid[i][j] == door_symbol:  # Door
                door_positions.append((i, j))
            if grid[i][j] in ['g', 'G']:
                gem_positions.append((i, j))

    # Find the nearest door that matches the requested key and is closest to the human
    closest_door = None
    min_distance = float('inf')
    for door_pos in door_positions:
        path_to_door = a_star_search(grid, human_pos, door_pos)
        if path_to_door:
            distance = len(path_to_door)
            if distance < min_distance:
                min_distance = distance
                closest_door = door_pos

    # Find the gem that is most accessible from the identified door
    closest_gem = None
    min_distance = float('inf')
    if closest_door:
        for gem_pos in gem_positions:
            path_to_gem = a_star_search(grid, closest_door, gem_pos)
            if path_to_gem:
                distance = len(path_to_gem)
                if distance < min_distance:
                    min_distance = distance
                    closest_gem = gem_pos

    # Identify all doors in the path to the gem and add required keys, including duplicates if needed
    required_key_counts = {}
    if closest_gem:
        path_to_gem = a_star_search(grid, closest_door, closest_gem)
        for step in path_to_gem:
            cell = grid[step[0]][step[1]]
            if cell in ['R', 'B', 'Y']:
                required_keys.add(cell.lower())
                required_key_counts[cell.lower()] = required_key_counts.get(cell.lower(), 0) + 1

    # Add the original key requested by human
    required_keys.add(key_symbol)
    required_key_counts[key_symbol] = required_key_counts.get(key_symbol, 0) + 1

    # Find optimal way to collect all required keys (considering multiple keys needed for multiple doors)
    key_positions = []
    for key in required_keys:
        for i in range(len(grid)):
            for j in range(len(grid[0])):
                if grid[i][j] == key:
                    key_positions.append((key, (i, j)))

    # Collect only the required number of keys, ensuring to collect multiple keys if needed
    collected_keys = []
    for key, key_pos in key_positions:
        if required_key_counts.get(key, 0) > 0:
            # Move to key
            path_to_key = a_star_search(grid, player_pos, key_pos)
            player_pos = move_and_print_path(path_to_key, player_pos, result)
            result.append(f"Pick_up_{key}_key")
            collected_keys.append(key)
            required_key_counts[key] -= 1
            if required_key_counts[key] == 0:
                del required_key_counts[key]
            if len(collected_keys) >= sum(required_key_counts.values()):
                break
            
    if closest_gem:
        # Determine if it's closer to go to the human or to the door
        path_to_human = a_star_search(grid, player_pos, human_pos)
        path_to_door = a_star_search(grid, player_pos, closest_door)

        if len(path_to_human) <= len(path_to_door):
            # Move directly to the human and drop keys
            result.append(f"Locate_human: {human_pos}")
            result.append("Move_to_Human:")
            player_pos = move_and_print_path(path_to_human, player_pos, result)
            for key in collected_keys:
                result.append(f"Drop_{key}_key")
        else:
            # Move to door, unlock it, then move to the gem
            path_to_door = a_star_search(grid, player_pos, closest_door)
            player_pos = move_and_print_path(path_to_door, player_pos, result)
            result.append(f"Unlock_{key_name}_door")
            
            # Move to gem
            path_to_gem = a_star_search(grid, closest_door, closest_gem)
            player_pos = move_and_print_path(path_to_gem, player_pos, result)
            result.append(f"Collect gem at {closest_gem}")
            
            # Move back to human
            path_to_human = a_star_search(grid, closest_gem, human_pos)
            result.append(f"Locate_human: {human_pos}")
            result.append("Move_to_Human:")
            player_pos = move_and_print_path(path_to_human, player_pos, result)
            for key in collected_keys:
                result.append(f"Drop_{key}_key")
    
    return player_pos

# Handle the instruction for collecting multiple keys optimally
def handle_multiple_keys(grid, player_pos, human_pos, key_symbol, result):
    result.append(f"Human requests {key_symbol} keys.")
    
    # Find all key positions
    key_positions = []
    for i in range(len(grid)):
        for j in range(len(grid[0])):
            if grid[i][j] == key_symbol.lower():
                key_positions.append((i, j))

    # Find the optimal path to collect only the required number of keys
    required_keys_count = len([cell for row in grid for cell in row if cell == key_symbol])
    min_path = None
    min_distance = float('inf')
    for perm in permutations(key_positions, required_keys_count):
        current_pos = player_pos
        total_path = []
        total_distance = 0
        for key_pos in perm:
            path = a_star_search(grid, current_pos, key_pos)
            total_path.extend(path)
            total_distance += len(path)
            current_pos = key_pos
        if total_distance < min_distance:
            min_distance = total_distance
            min_path = total_path

    # Move along the optimal path and collect keys
    collected_keys = 0
    if min_path:
        player_pos = move_and_print_path(min_path, player_pos, result)
        for _ in range(required_keys_count):
            result.append(f"Pick_up_{key_symbol}_key")
            collected_keys += 1
            if collected_keys == required_keys_count:
                break
    
    # Move to human and drop keys
    path_to_human = a_star_search(grid, player_pos, human_pos)
    result.append(f"Locate_human: {human_pos}")
    result.append("Move_to_Human:")
    player_pos = move_and_print_path(path_to_human, player_pos, result)
    for _ in range(required_keys_count):
        result.append(f"Drop_{key_symbol}_key")
    
    return player_pos

# Move along the path and print the steps
def move_and_print_path(path, start_pos, result):
    current_pos = start_pos
    for step in path:
        movement = translate_movement(current_pos, step)
        result.append(f"{movement} {step}")
        current_pos = step
    return current_pos

# Write the result to a file
def write_result(filename, result):
    with open(filename, 'w') as f:
        for line in result:
            f.write(line + '\n')

# Main function
if __name__ == '__main__':
    grid_filename = 'Grid_configurations/3_grid.txt'  # Use the uploaded grid file path
    human_actions_filename = 'Human_actions/3_human.txt'  # Use the uploaded human actions file path
    result_filename = grid_filename.replace("grid", "result").replace(".txt", "_result.txt")
    
    grid = read_grid(grid_filename)
    human_actions = read_human_actions(human_actions_filename)
    
    execute_actions(grid, human_actions, result_filename)


