# Run with: streamlit run app.py

#[DEPLOY]
# Link: https://github.com/mwalde123/Nasa-Fireball-Streamlit.git

"""
NASA FIreballs Dataset 

Explores NASA's fireball records for a student, teacher, or 
amateur astronomer.
This program seeks to answer and provide a visual to each one of the questions below: 
  1. How many fireballs were recorded each year in the northern, southern or both hemispheres?
  2. Where did fireballs happen that were faster than a set parameter of speed (km/s) and
     a set papramter of height (km).
  3. What are the <number> most energetic fireballs ever recorded.

  AI used: ChatGPT, Claude

"""
import pandas as pd
import streamlit as st

# BEYOND THE SLIDES: pydeck
# What it does: draws an interactive map with styled dots and hover tooltips.
# Why it is here: the assignment requires a customized map made with PyDeck
# or Folium, and says st.map alone does not count. st.map (from the
# Streamlit lecture) can't do tooltips, so it can't replace this. pydeck
# is installed with Streamlit, so it needs nothing extra.
import pydeck as pdk

DATA_FILE = "nasa_fireballs.csv"

NUMBER_COLUMNS = ["energy", "impact-e", "lat", "lon", "alt", "vel"]

#[DICT_DRIVEN]
# These dictionaries drive the app's choices, math, labels, and colors:
# The HEMISHPERES dictionary sets the first questions options and filter
# The HEMISPHERE_COLORS sets the colors for each hemishpere in the bar chart
# The TABLE_LABELS sets the third questions table columns and units 
# The COLUMN_NOTES sets the about page at the beginning for the streamlit page that labels everything
# The DIRECTION_SIGNS sets the map corrdinates for accurate fireball placement
# REVISE: the AI originally used DIRECTION_SIGNS with .apply(), which kept on crashing 
# with a TypeError. I changed it to a loop with loc and checked that "41.8 S" became -41.8 
# and that the TypeError was no longer. 

DIRECTION_SIGNS = {"N": 1, "S": -1, "E": 1, "W": -1}

HEMISPHERES = {"Northern": "N", "Southern": "S"}

HEMISPHERE_COLORS = {"Northern": "#4682B4", "Southern": "#FF8C00"}

TABLE_LABELS = {
    "date": "Date and time (UTC)",
    "impact_kt": "Impact energy (kt)",
    "vel": "Speed (km/s)",
    "alt": "Altitude (km)",
    "latitude": "Latitude",
    "longitude": "Longitude",
}

COLUMN_NOTES = {
    "date": "When the fireball was brightest (UTC time)",
    "energy": "Light energy it gave off (joules, times 10 to the 10th)",
    "impact-e": "Estimated total energy (kilotons of TNT)",
    "lat / lat-dir": "Latitude in degrees, and N or S",
    "lon / lon-dir": "Longitude in degrees, and E or W",
    "alt": "Height above the ground when brightest (km)",
    "vel": "Speed when brightest (km/s)",
}


#[REUSE_FUNC]
# draw_bar_chart draws boht bar charts the same exact way. It first checks for mepty data,
# then it shows the title, the chart with labeled axed and colors for each differnt segment, 
# and a caution below the graph. The frist question bar chart has set colors, but question three 
# does not so it falls back on the set default which is red. 

def draw_bar_chart(data, title, x_label, y_label, color="#B22222", caution=""):

    if len(data) == 0:
        st.warning(f"There is no data to chart for: {title}")
        return

    st.write(f"**{title}**")
    st.bar_chart(data, x_label=x_label, y_label=y_label, color=color)

    if caution != "":
        st.write(f"**Caution:** {caution}")


#[AI_REWRITE]
#
# The AI's version:
#
# def year_from_date(date):
#     day_part = str(date).strip().split(" ")[0]    # "2/15/2013"
#     if "/" in day_part:
#         pieces = day_part.split("/")              # ["2", "15", "2013"]
#         year_text = pieces[len(pieces) - 1]       # year is last
#     else:
#         pieces = day_part.split("-")              # ["2013", "02", "15"]
#         year_text = pieces[0]                     # year is first
#     if len(pieces) != 3 or not year_text.isdigit():
#         return 0
#     year = int(year_text)
#     if len(year_text) == 2:
#         if year < 50:
#             year = 2000 + year
#         else:
#             year = 1900 + year
#     elif len(year_text) != 4:
#         return 0
#     return year
# My version direclty below: 

def get_years(dates):
    # 1. turn each text value into a real date; unreadable value become NaT
    when = pd.to_datetime(dates, errors="coerce")
    # 2. takes the year out of every date
    years = when.dt.year
    return when, years


def load_data():

    df = pd.read_csv(DATA_FILE)

    # [INPUT_CHECK] one out of place value like a space or unit will make pandas
    # read the entire number column as a text value and break the math.
    # to_numeric with the errors="coerce" prevents this by turning any non-number value into a 
    # NaN instead. 
    for column in NUMBER_COLUMNS:
        df[column] = pd.to_numeric(df[column], errors="coerce")

    df["when"], df["year"] = get_years(df["date"])
    skipped = df["when"].isna().sum()
    df = df.dropna(subset=["when"])
    df["year"] = df["year"].astype(int)

    # [DICT_DRIVEN] This turns a vlaue like lat 54.8 with lat-dir "S"
    # into -54.8 so that the map is correct. The AI's version origianlly 
    # produced a Type Error becuase .apply() gave back text and kept crashing the 
    # program. AI version: df["lat"] * df["lat-dir"].apply(direction_sign).
    # Now a loop over DIRECTION_SIGNS uses loc to change only the matching rows. 

    df["latitude"] = df["lat"]
    df["longitude"] = df["lon"]
    for direction in DIRECTION_SIGNS:
        sign = DIRECTION_SIGNS[direction]
        lat_rows = df["lat-dir"].str.strip() == direction
        lon_rows = df["lon-dir"].str.strip() == direction
        df.loc[lat_rows, "latitude"] = df["lat"] * sign
        df.loc[lon_rows, "longitude"] = df["lon"] * sign

    df["hemisphere"] = "Unknown"
    for name in HEMISPHERES:
        rows = df["lat-dir"].str.strip() == HEMISPHERES[name]
        df.loc[rows, "hemisphere"] = name

    df["impact_kt"] = df["impact-e"]

    df["radius"] = 40000 * df["impact_kt"] ** 0.33

    df["fireballs"] = 1

    return df, skipped


def show_about(df, skipped):

    st.header("About the data")
    st.write("A **fireball** is a meteor bright enough to be seen across a wide "
             "area. When a space rock hits the atmosphere, it heats up and "
             "glows; the biggest ones release as much energy as a small bomb, "
             "high above the ground. NASA's Center for Near Earth Object Studies "
             "lists the fireballs that U.S. government sensors detected.")

    with_speed = df.dropna(subset=["vel", "alt"])
    left, middle, right = st.columns(3)
    with left:
        st.metric("Fireballs on record", len(df))
    with middle:
        st.metric("Years covered", f"{df['year'].min()} to {df['year'].max()}")
    with right:
        st.metric("With speed and altitude", len(with_speed))

    st.write("**What each column means**")
    notes = {"Column": [], "Meaning": []}
    for column in COLUMN_NOTES:
        notes["Column"].append(column)
        notes["Meaning"].append(COLUMN_NOTES[column])
    st.dataframe(pd.DataFrame(notes).set_index("Column"))

    st.write("**How to use this app:** pick a question from the menu on the "
             "left. Each page has its own controls, and the chart or map "
             "updates as you change them.")

    st.write("**Cautions:** the sensors miss many fireballs, especially small "
             "ones and ones over areas they don't watch closely, so these are "
             "the fireballs that were detected, not every fireball. Speed and "
             "altitude are missing for many events, and energies are estimates.")
    if skipped > 0:
        st.warning(f"{skipped} row(s) in the file had a date that could not be "
                   "read and were left out.")


def show_yearly_counts(df):

    st.header("How many fireballs were recorded each year?")
    st.write("Pick one or both hemispheres to see how many fireballs U.S. "
             "government sensors recorded each year.")

    # BEYOND THE SLIDES: st.multiselect
    # What it does: a dropdown where the user can pick several options; it
    # returns a list of the ones picked.
    # Why it is here: my project plan's Question 1 uses a multiselect, so
    # the user can compare both hemispheres or look at one. The slides'
    # st.radio could replace it with "Both / Northern / Southern", but then
    # the app would no longer match the plan I turned in.
    # [DICT_DRIVEN] the options are HEMISPHERES' keys
    chosen = st.multiselect("Hemisphere(s)", list(HEMISPHERES.keys()),
                            default=list(HEMISPHERES.keys()))

    if len(chosen) == 0:
        st.warning("Pick at least one hemisphere to see the chart.")
        return

    shown = df[df["hemisphere"].isin(chosen)]
    if len(shown) == 0:
        st.warning("No fireballs with a known location match that choice.")
        return

    by_year = shown.pivot_table(index="year", columns="hemisphere",
                                values="fireballs", aggfunc="sum",
                                fill_value=0)
    #[DICT_DRIVEN] #[LIST_COMP] each hemisphere's color, in the order of
    # the table'scolumns, so the legend and the bars match up with each other.
    colors = [HEMISPHERE_COLORS[name] for name in by_year.columns]

    if len(chosen) == 1:
        title = f"Fireballs recorded per year: {chosen[0]} Hemisphere"
    else:
        title = "Fireballs recorded per year: both hemispheres"

    caution = (f"more fireballs in recent years mostly reflects better sensors "
               f"and more complete reporting, not more meteors. The last year, "
               f"{shown['year'].max()}, may not be complete yet, so its bar can "
               f"look low.")

    draw_bar_chart(by_year, title, "Year", "Fireballs recorded (count)",
                   colors, caution)

    years = set(shown["year"])
    every_year = set(range(min(years), max(years) + 1))
    no_fireballs = sorted(every_year - years)
    if len(no_fireballs) > 0:
        st.write(f"No fireballs were recorded in: {no_fireballs}. Those years "
                 "have no bar.")

    #[LOOP_VS_PANDAS]
    # Question: In the hemisphere(s) that the user chose, which year had the
    # most fireballs and how many did it have?

    # Loop and dictionary version: go through ever sing fireballs year once
    # and for every new year a counter starts at one and  every year already seen gets one added 
    # to that year and the largest number is the answer. 
    # Trace with both hemispheres: the first row is 2026, so
    # loop_counts = {2026: 1}; after all 888 rows, 2015 has the largest
    # count, 45.
    loop_counts = {}
    for year in shown["year"]:
        if year in loop_counts:
            loop_counts[year] += 1
        else:
            loop_counts[year] = 1
    loop_busiest = 0
    loop_most = 0
    for year in loop_counts:
        if loop_counts[year] > loop_most:
            loop_most = loop_counts[year]
            loop_busiest = year

    # Pandas version: value_counts counts each year, idxmax gives the year
    # with the largest count (pandas lecture)
    pandas_counts = shown["year"].value_counts()
    busiest = pandas_counts.idxmax()

    # Code that confirms both give the same result: same busiest year, same
    # count, and every year's count matches. 
    both_agree = (loop_busiest == busiest) and (loop_most == pandas_counts[busiest])
    for year in loop_counts:
        if loop_counts[year] != pandas_counts[year]:
            both_agree = False
    print("Loop and dictionary agree with pandas value_counts:", both_agree)

    st.write(f"Busiest year: **{busiest}**, with {pandas_counts[busiest]} fireballs.")


def show_speed_altitude_map(df):

    st.header("Where did the fastest fireballs happen?")
    st.write("Choose a minimum speed and an altitude range. Each dot is one "
             "fireball; larger dots released more energy. Hover over a dot "
             "for its details.")

    known = df.dropna(subset=["vel", "alt", "latitude", "longitude", "impact_kt"])
    if len(known) == 0:
        st.warning("No fireballs in the data have speed, altitude, and location.")
        return

    fastest = int(known["vel"].max()) + 1
    lowest_alt = int(known["alt"].min())
    highest_alt = int(known["alt"].max()) + 1
    average_speed = int(known["vel"].mean())
    min_speed = st.slider("Minimum speed (km/s)", 0, fastest, average_speed)

    # BEYOND THE SLIDES: a range slider
    # What it does: giving st.slider a pair of numbers, (low, high), as its
    # starting value draws one slider with two handles, and it returns both
    # numbers.
    # Why it is here: my project plan's Question 2 asks for an altitude
    # range with a range slider. Two separate sliders from the slides
    # ("Lowest altitude" and "Highest altitude") would also work, but they
    # would let the user set the lowest above the highest.
    low, high = st.slider("Altitude range (km)", lowest_alt, highest_alt,
                          (lowest_alt, highest_alt))

    shown = known[(known["vel"] > min_speed) & (known["alt"] >= low) & (known["alt"] <= high)]

    left, right = st.columns(2)
    with left:
        st.metric("Fireballs shown", len(shown))
    with right:
        st.metric("With speed, altitude, and location", len(known))
    if len(shown) == 0:
        st.warning("No fireballs match. Try a lower minimum speed or a wider "
                   "altitude range.")
        return

    # BEYOND THE SLIDES: the PyDeck map (see the import at the top)
    # What it does: ScatterplotLayer draws one orange dot per fireball at its
    # longitude and latitude, sized by the radius column, with a white
    # outline. pickable=True turns on the hover tooltip, which fills in
    # {date}, {vel} and the rest from each row's columns.
    # Why it is here: the assignment's required customized map.
    layer = pdk.Layer(
        "ScatterplotLayer",
        data=shown,
        get_position="[longitude, latitude]",
        get_radius="radius",
        get_fill_color=[232, 89, 12, 170],
        get_line_color=[255, 255, 255],
        stroked=True,
        line_width_min_pixels=1,
        radius_min_pixels=4,
        pickable=True,
    )
    view = pdk.ViewState(latitude=20, longitude=0, zoom=0.7)
    tooltip = {"text": "{date} UTC\nSpeed: {vel} km/s\nAltitude: {alt} km\n"
                       "Impact energy: {impact_kt} kt"}
    st.pydeck_chart(pdk.Deck(layers=[layer], initial_view_state=view,
                             tooltip=tooltip))

    st.write(f"**Caution:** only {len(known)} of {len(df)} fireballs have a "
             "speed, an altitude, and a location on record, so this map shows "
             "a sample of all fireballs, not every one.")


def show_top_energy(df):

    st.header("What are the most energetic fireballs ever recorded?")

    known = df.dropna(subset=["impact_kt"])
    if len(known) == 0:
        st.warning("No fireballs in the data have an impact energy.")
        return

    number = st.slider("How many fireballs to show", 5, 50, 10)

    top = known.sort_values("impact_kt", ascending=False).head(number)

    #[MANUAL_CALC]
    # My loop: one pass through every impact energy finds the largest
    # (running maximum) and adds them all up to fidn teh average value.
    # Trace: biggest starts at 0. The first energy, 0.18 kt, is bigger, so
    # biggest becomes 0.18 and so on until the largest value is found which 
    # ends at 441 kt (2/15/2013). total ends as the sum of all energies,
    # and average = total / number of fireballs, which is about 1.31 kt.
    biggest = 0
    total = 0
    for energy in known["impact_kt"]:
        if energy > biggest:
            biggest = energy
        total += energy
    average = total / len(known)

    # The code that compares my results with pandas .max() and .mean()
    left, right = st.columns(2)
    with left:
        st.metric("Largest impact energy (kt)", f"{biggest:.2f}")
        st.write(f"Loop: {biggest:.2f}, pandas .max(): {known['impact_kt'].max():.2f}")
    with right:
        st.metric("Average impact energy (kt)", f"{average:.2f}")
        st.write(f"Loop: {average:.2f}, pandas .mean(): {known['impact_kt'].mean():.2f}")

    ranks = list(range(1, len(top) + 1))
    table = {"Rank": ranks}
    for column in TABLE_LABELS:
        table[TABLE_LABELS[column]] = list(top[column])
    st.write(f"**Top {number} fireballs by impact energy**")
    st.dataframe(pd.DataFrame(table).set_index("Rank"))

    hide_largest = st.checkbox("Hide the largest fireball from the chart so the "
                               "others are easier to compare")
    chart_rows = top
    chart_ranks = ranks
    title = f"Impact energy of the top {number} fireballs (1 = most energetic)"
    if hide_largest:
        chart_rows = top.iloc[1:]
        chart_ranks = ranks[1:]
        title = f"Impact energy of fireballs 2 to {number}"

    chart = pd.DataFrame({"Rank": chart_ranks,
                          "Impact energy (kt)": list(chart_rows["impact_kt"])})

    label = known["impact_kt"].idxmax()
    caution = (f"impact energy is estimated by NASA from the light each fireball "
               f"gave off, in kilotons of TNT (1 kt is the energy of 1,000 tons "
               f"of TNT). The largest event, on {known.loc[label, 'date']}, at "
               f"{known.loc[label, 'impact_kt']:.0f} kt, is far larger than the "
               f"rest, which is why the chart can hide it.")

    draw_bar_chart(chart.set_index("Rank"), title,
                   "Rank (see the table for each date)",
                   "Impact energy (kilotons of TNT)", caution=caution)


def main():
    st.title("Fireballs Over Earth")
    st.write("When, where, and how powerful were the brightest meteors that "
             "hit Earth's atmosphere? Use the menu on the left to explore NASA's "
             "fireball records. Built for students, teachers, and amateur astronomers.")

    #[INPUT_CHECK]
    # try / except: hwen a data file is missing, a message is shown instead of a crash. 
    # if: a file with no readable dates gets a message that shows what the
    # first date looks like, so the user can see what went wrong.
    # Other checks handle things like text in number columns (load_data),
    # nothing being selcted, and no matches. 
    try:
        df, skipped = load_data()
    except FileNotFoundError:
        st.warning(f"Could not find {DATA_FILE}. Put it in the same folder as this app.")
        return

    if len(df) == 0:
        first_date = list(pd.read_csv(DATA_FILE)["date"].head(1))
        st.warning(f"{DATA_FILE} has no rows with a readable date. The first "
                   f"date in the file is {first_date}; dates should look like "
                   f"2/15/2013 3:20.")
        return

    pages = ["About the data", "Fireballs per year", "Map by speed and altitude",
             "Most energetic fireballs"]
    with st.sidebar:
        st.header("Explore")
        page = st.radio("Choose a page", pages)
        st.write("Data: NASA CNEOS Fireball and Bolide Reports "
                 "(cneos.jpl.nasa.gov/fireballs)")

    if page == pages[0]:
        show_about(df, skipped)
    elif page == pages[1]:
        show_yearly_counts(df)
    elif page == pages[2]:
        show_speed_altitude_map(df)
    else:
        show_top_energy(df)


main()
