"""
=====================================================================
   SUDOKU SOLVER  —  Streamlit Desktop Edition
=====================================================================

"""

import streamlit as st
import copy

# ===========================
# PAGE CONFIG
# ===========================

st.set_page_config(
    page_title="Sudoku Solver Pro",
    page_icon="🧩",
    layout="wide"
)

# ===========================
# DARK THEME CSS
# ===========================

st.markdown("""
<style>

.stApp{
    background:#0f1626;
    color:white;
}

.block-container{
    padding-top:1.5rem;
}

h1{
    color:#3fd0c9;
    text-align:center;
}

h3{
    color:#f4c95d;
}

div[data-testid="stNumberInput"] input{
    text-align:center;
    font-size:22px;
    font-weight:bold;
    background:#1d2740;
    color:white;
    border-radius:6px;
}

div[data-testid="stNumberInput"] button{
    display:none;
}

.stButton>button{
    width:100%;
    background:#161f36;
    color:#3fd0c9;
    border:1px solid #3fd0c9;
    border-radius:8px;
    font-weight:bold;
}

.stButton>button:hover{
    background:#3fd0c9;
    color:black;
}

</style>
""", unsafe_allow_html=True)


import random
import time


def is_valid(board, num, pos):

    r, c = pos

    for j in range(9):
        if board[r][j] == num and j != c:
            return False

    for i in range(9):
        if board[i][c] == num and i != r:
            return False

    br = (r//3)*3
    bc = (c//3)*3

    for i in range(br, br+3):
        for j in range(bc, bc+3):
            if board[i][j] == num and (i,j)!=pos:
                return False

    return True


def find_empty(board):

    for i in range(9):
        for j in range(9):

            if board[i][j]==0:
                return i,j

    return None


def solve_board(board):

    empty = find_empty(board)

    if empty is None:
        return True

    row,col = empty

    for num in range(1,10):

        if is_valid(board,num,(row,col)):

            board[row][col]=num

            if solve_board(board):
                return True

            board[row][col]=0

    return False


def get_hint(board):

    temp = copy.deepcopy(board)

    if solve_board(temp):

        empties=[]

        for i in range(9):
            for j in range(9):

                if board[i][j]==0:
                    empties.append((i,j))

        if len(empties)==0:
            return None

        r,c=random.choice(empties)

        return r,c,temp[r][c]

    return None



def generate_random_puzzle(clues=32):

    board=[[0]*9 for _ in range(9)]

    def fill(board):

        empty=find_empty(board)

        if empty is None:
            return True

        r,c=empty

        nums=list(range(1,10))
        random.shuffle(nums)

        for n in nums:

            if is_valid(board,n,(r,c)):

                board[r][c]=n

                if fill(board):
                    return True

                board[r][c]=0

        return False

    fill(board)

    cells=[(i,j) for i in range(9) for j in range(9)]

    random.shuffle(cells)

    for i,j in cells[:81-clues]:
        board[i][j]=0

    return board


# ===========================
# SAMPLE PUZZLES
# ===========================

SAMPLE_PUZZLES = {

"Classic":[
[5,3,0,0,7,0,0,0,0],
[6,0,0,1,9,5,0,0,0],
[0,9,8,0,0,0,0,6,0],
[8,0,0,0,6,0,0,0,3],
[4,0,0,8,0,3,0,0,1],
[7,0,0,0,2,0,0,0,6],
[0,6,0,0,0,0,2,8,0],
[0,0,0,4,1,9,0,0,5],
[0,0,0,0,8,0,0,7,9]
],

"Easy Demo":[
[1,0,0,4,8,9,0,0,6],
[7,3,0,0,0,0,0,4,0],
[0,0,0,0,0,1,2,9,5],
[0,0,7,1,2,0,6,0,0],
[5,0,0,7,0,3,0,0,8],
[0,0,6,0,9,5,7,0,0],
[9,1,4,6,0,0,0,0,0],
[0,2,0,0,0,0,0,3,7],
[8,0,0,5,1,2,0,0,4]
]

}

# ===========================
# SESSION STATE
# ===========================

if "board" not in st.session_state:
    st.session_state.board = copy.deepcopy(SAMPLE_PUZZLES["Classic"])

if "given" not in st.session_state:
    st.session_state.given = [
        [v!=0 for v in row]
        for row in SAMPLE_PUZZLES["Classic"]
    ]

# ===========================
# EXTRA SESSION STATE
# ===========================

if "original_board" not in st.session_state:
    st.session_state.original_board = copy.deepcopy(st.session_state.board)

if "solution" not in st.session_state:
    st.session_state.solution = None

if "message" not in st.session_state:
    st.session_state.message = "Welcome to Sudoku Solver Pro!"


# ===========================
# TITLE
# ===========================

st.title("🧩 Sudoku Solver Pro")

st.caption("Professional Sudoku Solver using Backtracking Algorithm")

filled = sum(
    cell != 0
    for row in st.session_state.board
    for cell in row
)

empty = 81 - filled

col1, col2, col3 = st.columns(3)

with col1:
    st.metric("Filled", filled)

with col2:
    st.metric("Empty", empty)

with col3:
    st.metric(
        "Difficulty",
        st.session_state.get("current_difficulty", "Classic")
    )


# ===========================
# SIDEBAR
# ===========================



with st.sidebar:

    st.header("🎮 Controls")

    puzzle = st.selectbox(
        "Choose Puzzle",
        list(SAMPLE_PUZZLES.keys())
    )

    if st.button("📥 Load Puzzle"):

        st.session_state.board = copy.deepcopy(
            SAMPLE_PUZZLES[puzzle]
        )

        st.session_state.original_board = copy.deepcopy(
            SAMPLE_PUZZLES[puzzle]
        )

        st.session_state.given = [
            [v != 0 for v in row]
            for row in SAMPLE_PUZZLES[puzzle]
        ]

        st.session_state.solution = None
        st.session_state.message = f"{puzzle} loaded."

        st.rerun()

    st.divider()

    difficulty = st.selectbox(
        "Difficulty",
        ["Easy", "Medium", "Hard"]
    )

    st.session_state.current_difficulty = difficulty

    if difficulty == "Easy":
        clues = 40
    elif difficulty == "Medium":
        clues = 32
    else:
        clues = 25

    if st.button("🎲 Random Puzzle"):

        board = generate_random_puzzle(clues)

        st.session_state.board = copy.deepcopy(board)
        st.session_state.original_board = copy.deepcopy(board)

        st.session_state.given = [
            [v != 0 for v in row]
            for row in board
        ]

        st.session_state.message = f"{difficulty} puzzle generated."

        st.rerun()

    st.divider()

    if st.button("🔄 Restart Puzzle"):

        st.session_state.board = copy.deepcopy(
            st.session_state.original_board
        )

        st.session_state.message = "Puzzle restarted."

        st.rerun()

    if st.button("🧹 Clear Board"):

        st.session_state.board = [[0] * 9 for _ in range(9)]

        st.session_state.given = [
            [False] * 9 for _ in range(9)
        ]

        st.session_state.message = "Board cleared."

        st.rerun()

    st.divider()

    st.info(st.session_state.message)




# ===========================
# GRID
# ===========================

board = st.session_state.board
given = st.session_state.given

for i in range(9):

    cols = st.columns(9)

    for j in range(9):

        with cols[j]:

            value = st.number_input(

                label="",

                min_value=0,

                max_value=9,

                value=int(board[i][j]),

                key=f"{i}{j}",

                label_visibility="collapsed",

                disabled=given[i][j]

            )

            board[i][j]=value

st.session_state.board=board

st.divider()

col1, col2, col3 = st.columns(3)

with col1:

    if st.button("✔ Check Solution",use_container_width=True):

        temp=copy.deepcopy(st.session_state.board)

        if solve_board(temp):

            if temp==st.session_state.board:

                st.success("🎉 Correct Solution!")

            else:

                st.error("❌ Incorrect Solution")

        else:

            st.error("Puzzle cannot be solved.")

with col2:

    if st.button("💡 Hint",use_container_width=True):

        hint=get_hint(st.session_state.board)

        if hint:

            r,c,val=hint

            st.session_state.board[r][c]=val

            st.rerun()

        else:

            st.warning("No Hint Available")

with col3:

    if st.button("▶ Solve",use_container_width=True):

        board=copy.deepcopy(st.session_state.board)

        start=time.perf_counter()

        if solve_board(board):

            elapsed=(time.perf_counter()-start)*1000

            st.session_state.board=board

            st.balloons()

            st.success(f"🎉 Sudoku Solved Successfully!\n\nTime : {elapsed:.2f} ms"
)

            st.rerun()

        else:

            st.error("No Solution Exists")