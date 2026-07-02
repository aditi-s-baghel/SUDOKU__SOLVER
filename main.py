#                 ---------------               SUDOKU SOLVER             ---------------


board = [
    [5,3,0,0,7,0,0,0,0],
    [6,0,0,1,9,5,0,0,0],
    [0,9,8,0,0,0,0,6,0],

    [8,0,0,0,6,0,0,0,3],
    [4,0,0,8,0,3,0,0,1],
    [7,0,0,0,2,0,0,0,6],

    [0,6,0,0,0,0,2,8,0],
    [0,0,0,4,1,9,0,0,5],
    [0,0,0,0,8,0,0,7,9]
]

def print_board(board):

    for i in range(9):

        if i != 0 and i % 3 == 0:
            print("-" * 21)

        for j in range(9):

            if j != 0 and j % 3 == 0:
                print("|", end=" ")

            if board[i][j] == 0:
                print(".", end=" ")
            else:
                print(board[i][j], end=" ")

        print()


def find_empty(board):
    for i in range(9):
        for j in range(9):

            if board[i][j] == 0:
                return (i, j)

    return None


def is_valid(board,num,pos):

    # Row 
    for j in range(9):

        if board[pos[0]][j] == num and j != pos[1]:
            return False
    # Column
    for i in range(9):

        if board[i][pos[1]] == num and i != pos[0]:
            return False
        
    # BOX    
    box_row = pos[0] // 3
    box_col = pos[1] // 3

    start_row = box_row * 3
    start_col = box_col * 3

    for i in range(start_row, start_row + 3):
        for j in range(start_col, start_col + 3):

            if board[i][j] == num and (i, j) != pos:
                return False

    return True


def solve(board):

    find = find_empty(board)

    if not find:
        return True

    row, col = find

    for num in range(1, 10):

        if is_valid(board, num, (row, col)):

            board[row][col] = num

            if solve(board):
                return True

            board[row][col] = 0

    return False



print("Original Sudoku:\n")
print_board(board)

if solve(board):
    print("\nSolved Sudoku:\n")
    print_board(board)
else:
    print("No solution exists.")