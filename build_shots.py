#!/usr/bin/env python3
"""Build shots.json for 'The Current War' (~120 shots, zero repeated hero images,
strict type alternation, strict orientation checks, exact word-synced timestamps)."""
import json
import os
from PIL import Image

PROJ = os.path.dirname(os.path.abspath(__file__))

DIMS = {}
for fn in os.listdir(os.path.join(PROJ, "img")):
    if fn.endswith(".jpg"):
        k = os.path.splitext(fn)[0]
        with Image.open(os.path.join(PROJ, "img", fn)) as im:
            DIMS[k] = im.size  # (w, h)

DURATION = 666.0

# Split strategy:
# - Every hero shot uses a UNIQUE image (only desk.target is reused immediately by Shot 1 living).
# - No two consecutive shots share the same type (except desk -> living).
# - Every living and year image is strictly landscape (w >= h).
# - All 1880s/1890s labels accurately describe the photo (e.g., Keene NH != NYC).
# - Title hits paired with music silence gaps right before them.

shots = [
    # ==================== COLD OPEN (0.00 - 87.62) ====================
    {
        "type": "desk", "start": 0.0,
        "prints": [
            "nyc_1870_broadway", "edison_pat_mfg", "edison_pat_globe",
            "nyc_1883_battery", "steam_engine_plate", "vanderbilt_mansion"
        ],
        "target": "ny_gaslight_1882",
        "year": {
            "text": "1882", "at": 1.15,
            "info": ["SEPTEMBER 4, 1882 · NEW YORK", "Before electricity lit the night"]
        }
    },
    {
        "type": "living", "start": 3.82, "in": "cut", "image": "ny_gaslight_1882",
        "label": "New York by gaslight, 1882", "label_at": 4.3,
        "smoke": [[500, 620, 0.55], [1420, 560, 0.45]],
        "zoom": 1.09, "pan": 36, "dark": 0.06, "mode": "sepia", "ambience": "fire"
    },
    # 9.48: Cities huddled around kerosene, coal gas, flickering tallow...
    {
        "type": "postcard", "start": 9.48, "in": "blurwash", "layout": "hero_left",
        "photos": [
            {"img": "nyc_1880_fifth", "label": "Fifth Avenue, c. 1880"},
            {"img": "edison_pat_lamp1", "label": "Early lamp design"}
        ],
        "lines": [
            {"text": ["Kerosene, coal gas,"], "at": 10.3},
            {"text": ["flickering tallow."], "at": 12.1}
        ],
        "fg_text": "borrow light from flames"
    },
    # 16.0: burned down whole neighborhoods every winter
    {
        "type": "living", "start": 15.74, "in": "cut", "image": "nyc_1884_broadway",
        "label": "Broadway & 23rd St., c. 1884", "label_at": 16.2,
        "smoke": [[1280, 540, 0.65]],
        "zoom": 1.07, "pan": -32, "dark": 0.08, "mode": "bw", "ambience": "wind"
    },
    # 22.36: Then, on a humid Monday afternoon in September of 1882
    {
        "type": "year", "start": 22.36, "in": "cut", "image": "nyc_1882_wall_view",
        "year": {
            "text": "1882", "at": 24.95, "side": "right",
            "info": ["SEPTEMBER 1882 · WALL STREET", "A moment that changed night"]
        },
        "foot": "Wall Street from William Street, New York, c. 1882."
    },
    # 29.0: headquarters of JP Morgan on Wall Street
    {
        "type": "plates", "start": 29.0, "in": "bfly",
        "plates": [{"img": "jp_morgan_steichen", "ring_at": 30.0}],
        "card": {
            "head": "WALL STREET, 3:00 P.M.", "at": 29.4,
            "lines": [
                "Inside J. P. Morgan's headquarters, a 35-year-old",
                "inventor waits with oil-stained hands."
            ]
        }
    },
    # 33.4: wrinkled black suit, hands stained with oil, pocket watch toward 3
    {
        "type": "postcard", "start": 33.6, "in": "blurwash", "layout": "hero_center",
        "photos": [{"img": "edison_1878", "label": "Thomas Edison, 1878"}],
        "lines": [
            {"text": ["Oil-stained hands."], "at": 34.4},
            {"text": ["Ticking toward 3 p.m."], "at": 36.6}
        ],
        "fg_text": "wall street 1882"
    },
    # 39.38: Across town, on Pearl Street...
    {
        "type": "living", "start": 39.38, "in": "cut", "image": "pearl_plant",
        "label": "Pearl Street Station, New York", "label_at": 39.8,
        "smoke": [[420, 480, 0.6], [1320, 460, 0.55]],
        "zoom": 1.08, "pan": 40, "dark": 0.04, "mode": "bw", "ambience": "wind"
    },
    # 43.4: six massive steam-driven dynamos, nicknamed jumbos
    {
        "type": "postcard", "start": 43.4, "in": "blurwash", "layout": "hero_center",
        "photos": [
            {"img": "edison_hd11022", "label": "Pearl Street dynamos"},
            {"img": "edison_dynamo_jumbo", "label": "Jumbo dynamo"}
        ],
        "lines": [
            {"text": ["Six Jumbo dynamos"], "at": 43.7},
            {"text": ["in a warehouse."], "at": 45.6}
        ],
        "fg_text": "steam and copper"
    },
    # 48.30: Coal roared in the basement boilers
    {
        "type": "living", "start": 48.30, "in": "cut", "image": "steam_boiler_1880",
        "label": "Coal-fired steam boiler, c. 1880", "label_at": 48.7,
        "smoke": [[760, 520, 0.9], [1160, 480, 0.75]],
        "zoom": 1.09, "pan": 28, "dark": 0.07, "mode": "bw", "ambience": "fire"
    },
    # 51.34: Copper rods hummed beneath the cobblestones
    {
        "type": "postcard", "start": 51.34, "in": "blurwash", "layout": "wide_portrait",
        "photos": [
            {"img": "laying_tubes_detail", "label": "Harper's Weekly, 1882"},
            {"img": "laying_tubes_full", "label": "Underground tubes"}
        ],
        "lines": [
            {"text": ["Copper rods hummed"], "at": 51.6},
            {"text": ["beneath the streets."], "at": 52.8}
        ]
    },
    # 54.66: At exactly 3 p.m., Thomas Alva Edison pulled a switch
    {
        "type": "living", "start": 54.66, "in": "cut", "image": "wall_st_strand",
        "label": "Wall Street, New York", "label_at": 55.1,
        "smoke": [],
        "zoom": 1.08, "pan": -30, "dark": 0.08, "mode": "sepia", "ambience": "none"
    },
    # 59.80: inside Morgan's office, without a match, smoke, flicker... 400 bulbs
    {
        "type": "postcard", "start": 59.80, "in": "blurwash", "layout": "hero_left",
        "photos": [
            {"img": "edison_pat_lamp2", "label": "Incandescent bulb patent"},
            {"img": "nyc_1880_wall", "label": "Wall Street, c. 1880"}
        ],
        "lines": [
            {"text": ["400 glass bulbs"], "at": 64.2},
            {"text": ["steady golden light."], "at": 66.0}
        ],
        "fg_text": "without a match or smoke"
    },
    # 68.08: Newspapers called it a miracle. Investors called it the future.
    {
        "type": "living", "start": 68.08, "in": "cut", "image": "fair_dedicatory1",
        "label": "Dawn of the electric age", "label_at": 68.6,
        "smoke": [],
        "zoom": 1.07, "pan": 34, "dark": 0.05, "mode": "bw", "ambience": "wind"
    },
    # 73.80: But what almost no one understood on that afternoon...
    {
        "type": "postcard", "start": 73.80, "in": "blurwash", "layout": "hero_center",
        "photos": [{"img": "fair_elec_loc", "label": "Electric age exhibition"}],
        "lines": [
            {"text": ["The opening shot"], "at": 77.9},
            {"text": ["of an industrial war."], "at": 79.1}
        ]
    },
    # 79.80: TITLE HIT
    {
        "type": "title", "start": 79.80, "in": "bfly",
        "title": "THE CURRENT WAR", "sub": "Edison · Westinghouse · Tesla",
        "at": 79.95, "sub_at": 81.15
    },
    # 83.20: not over whether... but over how the current would flow
    {
        "type": "postcard", "start": 83.20, "in": "blurwash", "layout": "hero_left",
        "photos": [{"img": "fair_dedicatory2", "label": "The battle to wire America"}],
        "lines": [
            {"text": ["Not whether to wire"], "at": 83.4},
            {"text": ["but how current flows."], "at": 85.1}
        ],
        "fg_text": "how current flows"
    },

    # ==================== ACT I: THE WIZARD AND HIS WIRE (87.62 - 204.80) ====================
    # 87.62: To understand why Thomas Edison fought so ruthlessly...
    {
        "type": "living", "start": 87.62, "in": "cut", "image": "menlo_park_lab",
        "label": "Edison's Menlo Park Lab, N.J.", "label_at": 88.2,
        "smoke": [],
        "zoom": 1.08, "pan": 38, "dark": 0.04, "mode": "bw", "ambience": "wind"
    },
    # 96.72: Wasn't just an inventor. World's first modern tech titan.
    {
        "type": "postcard", "start": 96.72, "in": "blurwash", "layout": "hero_left",
        "photos": [{"img": "edison_1880_proto", "label": "Thomas Alva Edison"}],
        "lines": [
            {"text": ["Not just an inventor."], "at": 97.1},
            {"text": ["The first tech titan."], "at": 100.2}
        ],
        "fg_text": "wizard of menlo park"
    },
    # 102.92: Minor invention every 10 days, big thing every 6 months
    {
        "type": "living", "start": 102.92, "in": "cut", "image": "edison_phonograph_pat",
        "label": "Edison phonograph mechanism", "label_at": 103.5,
        "smoke": [],
        "zoom": 1.08, "pan": 35, "dark": 0.04, "mode": "sepia", "ambience": "none"
    },
    # 111.44: Early 1880s: phonograph, telegraph, incandescent light bulb
    {
        "type": "plates", "start": 111.44, "in": "bfly",
        "plates": [
            {"img": "edison_phonograph"},
            {"img": "edison_bulb_pat_draw", "ring_at": 118.2}
        ],
        "card": {
            "head": "MENLO PARK INVENTIONS", "at": 112.0,
            "lines": [
                "The phonograph, the improved telegraph,",
                "and a practical incandescent light bulb."
            ]
        }
    },
    # 120.74: Backed by JP Morgan and the Vanderbilt family
    {
        "type": "postcard", "start": 120.74, "in": "blurwash", "layout": "wide_portrait",
        "photos": [
            {"img": "edison_pearl_king", "label": "Pearl & Elm St. Station"},
            {"img": "vanderbilt_portrait", "label": "W. H. Vanderbilt"}
        ],
        "lines": [
            {"text": ["Backed by Morgan"], "at": 121.1},
            {"text": ["and the Vanderbilts."], "at": 122.2}
        ]
    },
    # 126.26: Wire every home, factory, street corner in America
    {
        "type": "living", "start": 126.26, "in": "cut", "image": "streetcar_1890s",
        "label": "Early electric street railway", "label_at": 126.8,
        "smoke": [],
        "zoom": 1.07, "pan": -36, "dark": 0.04, "mode": "bw", "ambience": "wind"
    },
    # 132.72: His system ran on direct current, DC
    {
        "type": "title", "start": 132.72, "in": "bfly",
        "title": "DIRECT CURRENT", "sub": "one way · low voltage",
        "at": 133.0, "sub_at": 134.1
    },
    # 136.0: Water flowing steadily down a river in one direction
    {
        "type": "living", "start": 136.0, "in": "cut", "image": "tram_siemens_1881",
        "label": "Siemens electric tram, 1881", "label_at": 136.5,
        "smoke": [],
        "zoom": 1.08, "pan": 40, "dark": 0.04, "mode": "sepia", "ambience": "wind"
    },
    # 141.68: Electrons leave station, travel down wire, light bulb, return
    {
        "type": "postcard", "start": 141.68, "in": "blurwash", "layout": "hero_center",
        "photos": [{"img": "fair_great_int", "label": "Electrical wiring hall"}],
        "lines": [
            {"text": ["Out to the bulb,"], "at": 144.2},
            {"text": ["and back again."], "at": 145.9}
        ]
    },
    # 148.0: At low voltage around 110 volts, safe inside a living room
    {
        "type": "living", "start": 148.0, "in": "cut", "image": "steel_wire_1890",
        "label": "American wire works, 1890", "label_at": 148.6,
        "smoke": [],
        "zoom": 1.08, "pan": -34, "dark": 0.04, "mode": "bw", "ambience": "wind"
    },
    # 153.88: Worked wonderfully in dense neighborhoods like Wall Street; fortune
    {
        "type": "postcard", "start": 153.88, "in": "blurwash", "layout": "hero_left",
        "photos": [{"img": "fair_dedicatory3", "label": "Gilded Age cities"}],
        "lines": [
            {"text": ["Dense neighborhoods."], "at": 155.3},
            {"text": ["A vast fortune."], "at": 158.6}
        ],
        "fg_text": "wall street"
    },
    # 161.14: Except for one brutal law of physics -> TITLE HIT
    {
        "type": "title", "start": 161.14, "in": "bfly",
        "title": "ONE FATAL FLAW", "sub": "the law of resistance",
        "at": 161.3, "sub_at": 162.4
    },
    # 164.86: Electricity loses pressure, voltage, radiated as wasted heat
    {
        "type": "living", "start": 164.86, "in": "cut", "image": "pittsburgh_furnace_1880",
        "label": "Industrial furnace works, 1880", "label_at": 165.4,
        "smoke": [[620, 420, 0.9], [1180, 450, 0.8]],
        "zoom": 1.09, "pan": -36, "dark": 0.08, "mode": "bw", "ambience": "fire"
    },
    # 171.10: Half a mile to a mile before bulbs turned dim and orange
    {
        "type": "postcard", "start": 171.10, "in": "blurwash", "layout": "hero_center",
        "photos": [{"img": "hydro_lachine_1900", "label": "Early generating hall"}],
        "lines": [
            {"text": ["Half a mile to a mile"], "at": 175.0},
            {"text": ["then dim and orange."], "at": 178.4}
        ],
        "fg_text": "wasted heat"
    },
    # 180.14: Coal-burning power plant on almost every square mile
    {
        "type": "living", "start": 180.14, "in": "cut", "image": "fair_allis_engine",
        "label": "Allis steam engine, 1893", "label_at": 180.7,
        "smoke": [[900, 450, 0.5]],
        "zoom": 1.08, "pan": 42, "dark": 0.06, "mode": "bw", "ambience": "fire"
    },
    # 187.84: Tearing up streets, thick copper cable, locking out rural America
    {
        "type": "postcard", "start": 187.84, "in": "blurwash", "layout": "hero_left",
        "photos": [{"img": "fair_ge_engine", "label": "Heavy dynamo drive"}],
        "lines": [
            {"text": ["Thick copper cable."], "at": 191.0},
            {"text": ["Rural towns locked out."], "at": 193.9}
        ]
    },
    # 194.92: Edison knew this. His engineers knew it. No better way.
    {
        "type": "living", "start": 194.92, "in": "cut", "image": "steam_loco_1880",
        "label": "Across distant rail towns, c. 1880", "label_at": 195.5,
        "smoke": [[760, 460, 0.8]],
        "zoom": 1.08, "pan": -36, "dark": 0.05, "mode": "sepia", "ambience": "wind"
    },

    # ==================== ACT II: THE OUTSIDERS (204.80 - 374.24) ====================
    # 204.80: Enter two men who saw what Edison refused to see
    {
        "type": "plates", "start": 204.80, "in": "bfly",
        "plates": [
            {"img": "westinghouse_1884", "ring_at": 206.0},
            {"img": "tesla_1890"}
        ],
        "card": {
            "head": "THE CHALLENGERS", "at": 205.2,
            "lines": [
                "Two men who saw past Edison's half-mile limit:",
                "George Westinghouse and Nikola Tesla."
            ]
        }
    },
    # 210.82: Pittsburgh industrialist, walrus mustache, hatred of monopolies
    {
        "type": "living", "start": 210.82, "in": "cut", "image": "westinghouse_estate",
        "label": "Solitude Estate, Pittsburgh", "label_at": 211.4,
        "smoke": [],
        "zoom": 1.08, "pan": 34, "dark": 0.04, "mode": "sepia", "ambience": "wind"
    },
    # 217.66: Railway air brake...
    {
        "type": "postcard", "start": 217.66, "in": "blurwash", "layout": "hero_left",
        "photos": [
            {"img": "westinghouse_brake_pat", "label": "Air brake patent, 1873"},
            {"img": "westinghouse_half", "label": "George Westinghouse"}
        ],
        "lines": [
            {"text": ["The railway air brake."], "at": 220.0},
            {"text": ["Stopping speeding trains."], "at": 221.9}
        ]
    },
    # 224.28: Pittsburgh's natural gas pipeline network
    {
        "type": "living", "start": 224.28, "in": "cut", "image": "steam_loco_cp",
        "label": "Compound steam locomotive", "label_at": 224.8,
        "smoke": [[520, 440, 0.85]],
        "zoom": 1.09, "pan": 46, "dark": 0.05, "mode": "bw", "ambience": "wind"
    },
    # 231.0: He understood distance. Business opportunity.
    {
        "type": "postcard", "start": 231.0, "in": "blurwash", "layout": "hero_center",
        "photos": [{"img": "westinghouse_work", "label": "Westinghouse at work"}],
        "lines": [
            {"text": ["He understood networks."], "at": 231.2},
            {"text": ["He saw opportunity."], "at": 238.5}
        ],
        "fg_text": "half-mile limit"
    },
    # 241.40: Westinghouse began investing in alternating current, AC
    {
        "type": "title", "start": 241.40, "in": "bfly",
        "title": "ALTERNATING CURRENT", "sub": "reversing dozens of times a second",
        "at": 241.7, "sub_at": 245.1
    },
    # 247.76: Alternating current reverses direction... chaotic
    {
        "type": "postcard", "start": 247.76, "in": "blurwash", "layout": "wide_portrait",
        "photos": [
            {"img": "westinghouse_ac_pat", "label": "AC system patent, 1887"},
            {"img": "westinghouse_loc1", "label": "George Westinghouse"}
        ],
        "lines": [
            {"text": ["Reversing direction"], "at": 251.9},
            {"text": ["dozens of times a sec."], "at": 253.0}
        ]
    },
    # 258.76: But AC has a superpower: the transformer
    {
        "type": "living", "start": 258.76, "in": "cut", "image": "niagara_transformers",
        "label": "Westinghouse AC transformers", "label_at": 259.3,
        "smoke": [],
        "zoom": 1.09, "pan": -36, "dark": 0.04, "mode": "bw", "ambience": "none"
    },
    # 264.32: Step up to thousands of volts, shoot across thin cheap wire
    {
        "type": "postcard", "start": 264.32, "in": "blurwash", "layout": "hero_left",
        "photos": [{"img": "fair_mfg_north", "label": "Long-distance illumination"}],
        "lines": [
            {"text": ["Thousands of volts"], "at": 265.5},
            {"text": ["across thin, cheap wire."], "at": 267.8}
        ]
    },
    # 270.16: Step it down safely before entering a house
    {
        "type": "living", "start": 270.16, "in": "cut", "image": "ames_ac_1891",
        "label": "Ames AC plant, Colorado, 1891", "label_at": 270.6,
        "smoke": [],
        "zoom": 1.08, "pan": 32, "dark": 0.04, "mode": "sepia", "ambience": "wind"
    },
    # 275.18: March 1886, Great Barrington, Massachusetts
    {
        "type": "year", "start": 275.18, "in": "cut", "image": "great_barrington_1911",
        "year": {
            "text": "1886", "at": 276.0, "side": "left",
            "info": ["MARCH 1886 · GREAT BARRINGTON", "23 businesses lit from a mile away"]
        },
        "foot": "Great Barrington, Massachusetts (1911 postcard view)."
    },
    # 281.6: 23 businesses lit from nearly a mile away — choked Edison's system
    {
        "type": "living", "start": 281.6, "in": "cut", "image": "fair_admin_s03",
        "label": "AC power at scale", "label_at": 282.1,
        "smoke": [],
        "zoom": 1.08, "pan": 30, "dark": 0.04, "mode": "bw", "ambience": "wind"
    },
    # 289.04: One missing piece: reliable AC motor
    {
        "type": "postcard", "start": 289.04, "in": "blurwash", "layout": "hero_left",
        "photos": [{"img": "tesla_meter_1890", "label": "Polyphase system meter, 1890"}],
        "lines": [
            {"text": ["One missing piece:"], "at": 289.8},
            {"text": ["a reliable AC motor."], "at": 291.2}
        ],
        "fg_text": "factory gears and streetcars"
    },
    # 297.32: Couldn't turn factory gears, streetcars, industrial age
    {
        "type": "living", "start": 297.32, "in": "cut", "image": "fair_mining_elec",
        "label": "Industrial power exhibits", "label_at": 297.8,
        "smoke": [],
        "zoom": 1.08, "pan": -32, "dark": 0.05, "mode": "bw", "ambience": "wind"
    },
    # 302.56: Arrived on a steamship in 1884, four cents, poetry, letter to Edison
    {
        "type": "year", "start": 302.56, "in": "cut", "image": "tesla_twain",
        "year": {
            "text": "1884", "at": 304.5, "side": "right",
            "info": ["NEW YORK · 1884", "Four cents and a letter to Edison"]
        },
        "foot": "Nikola Tesla's New York laboratory."
    },
    # 312.92: His name was Nikola Tesla
    {
        "type": "plates", "start": 312.92, "in": "bfly",
        "plates": [{"img": "tesla_around_1890", "ring_at": 313.8}],
        "card": {
            "head": "NIKOLA TESLA", "at": 313.2,
            "lines": [
                "A Serbian-born visionary who worked briefly for",
                "Edison in New York before they clashed."
            ]
        }
    },
    # 319.62: Clashed almost immediately — empiricist vs visionary
    {
        "type": "living", "start": 319.62, "in": "cut", "image": "tesla_colorado",
        "label": "Nikola Tesla with high-voltage gear", "label_at": 320.2,
        "smoke": [],
        "zoom": 1.08, "pan": 36, "dark": 0.05, "mode": "bw", "ambience": "none"
    },
    # 328.90: Visionary building machines inside his head
    {
        "type": "postcard", "start": 328.90, "in": "blurwash", "layout": "hero_center",
        "photos": [{"img": "tesla_egg_draw", "label": "Rotating magnetic field diagram"}],
        "lines": [
            {"text": ["Built entire machines"], "at": 330.5},
            {"text": ["inside his head."], "at": 332.0}
        ]
    },
    # 335.26: Edison dismissed AC; Tesla walked out, dug ditches in Manhattan
    {
        "type": "plates", "start": 335.26, "in": "bfly",
        "plates": [{"img": "westinghouse_loc2"}],
        "card": {
            "head": "WALKING OUT", "at": 335.7,
            "lines": [
                "Edison dismissed AC as impractical.",
                "Tesla walked out and dug ditches in Manhattan."
            ]
        }
    },
    # 345.08: 1888, AIEE lecture, polyphase induction motor
    {
        "type": "year", "start": 345.08, "in": "cut", "image": "fair_tesla_polyphase",
        "year": {
            "text": "1888", "at": 345.4, "side": "right",
            "info": ["MAY 1888 · AIEE LECTURE", "Tesla unveils the polyphase motor"]
        },
        "foot": "Tesla polyphase system exhibit."
    },
    # 353.12: No brushes. No sparks.
    {
        "type": "title", "start": 353.12, "in": "bfly",
        "title": "NO BRUSHES. NO SPARKS.", "sub": "tesla's induction motor",
        "at": 353.3, "sub_at": 355.0
    },
    # 357.40: Just a rotating magnetic field turning steel smoothly in silence
    {
        "type": "living", "start": 357.40, "in": "cut", "image": "fair_elec_29",
        "label": "Electricity Building, 1893", "label_at": 357.9,
        "smoke": [],
        "zoom": 1.08, "pan": 30, "dark": 0.04, "mode": "bw", "ambience": "none"
    },
    # 362.26: Westinghouse bought patents almost immediately
    {
        "type": "postcard", "start": 362.26, "in": "blurwash", "layout": "hero_left",
        "photos": [{"img": "westinghouse_1906", "label": "George Westinghouse, 1906"}],
        "lines": [
            {"text": ["Bought the patents."], "at": 363.3},
            {"text": ["Almost immediately."], "at": 364.2}
        ],
        "fg_text": "patents bought"
    },
    # 368.52: Blueprint for an entire continent's power grid
    {
        "type": "living", "start": 368.52, "in": "cut", "image": "fair_mfg_elec",
        "label": "Power for a continent, 1893", "label_at": 369.0,
        "smoke": [],
        "zoom": 1.08, "pan": -32, "dark": 0.04, "mode": "sepia", "ambience": "wind"
    },

    # ==================== ACT III: A WAR OF FEAR (374.24 - 512.76) ====================
    # 374.24: Thomas Edison did not concede.
    {
        "type": "plates", "start": 374.24, "in": "bfly",
        "plates": [{"img": "buffalo_ellicott"}],
        "card": {
            "head": "LOSING ON ECONOMICS", "at": 374.7,
            "lines": [
                "Thomas Edison did not concede as Westinghouse",
                "undercut bids in Buffalo, Pittsburgh, and Denver."
            ]
        }
    },
    # 381.46: Buffalo, Pittsburgh, Denver
    {
        "type": "living", "start": 381.46, "in": "cut", "image": "buffalo_canal",
        "label": "Buffalo, New York, 1890s", "label_at": 382.0,
        "smoke": [],
        "zoom": 1.08, "pan": 34, "dark": 0.06, "mode": "bw", "ambience": "wind"
    },
    # 388.26: TITLE HIT: A WAR OF FEAR
    {
        "type": "title", "start": 388.26, "in": "bfly",
        "title": "A WAR OF FEAR", "sub": "if not math, then panic",
        "at": 388.5, "sub_at": 394.1
    },
    # 396.20: Late 1880s NYC skyline tangled with overhead wires
    {
        "type": "postcard", "start": 396.20, "in": "blurwash", "layout": "wide_portrait",
        "photos": [
            {"img": "blizzard_street", "label": "New York City, March 1888"},
            {"img": "blizzard_wires", "label": "Overhead wires, NYC, 1888"}
        ],
        "lines": [
            {"text": ["Tangled overhead"], "at": 399.8},
            {"text": ["high-voltage wires."], "at": 402.2}
        ]
    },
    # 404.96: Linemen touched live cables and fell dead; amplified into panic
    {
        "type": "living", "start": 404.96, "in": "cut", "image": "blizzard_park_ave",
        "label": "Park Avenue, New York, 1888", "label_at": 405.5,
        "smoke": [],
        "zoom": 1.08, "pan": 36, "dark": 0.10, "mode": "bw", "ambience": "wind"
    },
    # 414.92: 84-page pamphlet: A Warning from the Edison Electric Light Company
    {
        "type": "postcard", "start": 414.92, "in": "blurwash", "layout": "hero_left",
        "photos": [{"img": "blizzard_wall", "label": "Wall Street, Blizzard of 1888"}],
        "lines": [
            {"text": ["An 84-page warning"], "at": 416.3},
            {"text": ["accidents in grim detail."], "at": 421.1}
        ],
        "fg_text": "full-scale panic"
    },
    # 424.96: Harold Brown secretly financed by Edison's lab
    {
        "type": "living", "start": 424.96, "in": "cut", "image": "blizzard_king1",
        "label": "New York after Blizzard of 1888", "label_at": 425.5,
        "smoke": [],
        "zoom": 1.08, "pan": -32, "dark": 0.12, "mode": "bw", "ambience": "wind"
    },
    # 432.26: Horrifying public demonstrations showing lethal high voltage
    {
        "type": "postcard", "start": 432.26, "in": "blurwash", "layout": "hero_center",
        "photos": [{"img": "blizzard_king2", "label": "New York streets, March 1888"}],
        "lines": [
            {"text": ["Public demonstrations"], "at": 432.9},
            {"text": ["of lethal voltage."], "at": 436.9}
        ]
    },
    # 439.60: Darkest chapter of the war (EPIC music starts here!)
    {
        "type": "living", "start": 439.60, "in": "cut", "image": "blizzard_brooklyn",
        "label": "Brooklyn, New York, 1888", "label_at": 440.1,
        "smoke": [[920, 560, 0.5]],
        "zoom": 1.10, "pan": -30, "dark": 0.16, "mode": "bw", "ambience": "wind"
    },
    # 446.10: Law replacing hanging with electricity; commission asked Edison
    {
        "type": "postcard", "start": 446.10, "in": "blurwash", "layout": "hero_center",
        "photos": [{"img": "blizzard_norwalk", "label": "Norwalk, Connecticut, 1888"}],
        "lines": [
            {"text": ["Asked which current"], "at": 452.3},
            {"text": ["would be deadliest."], "at": 454.3}
        ],
        "fg_text": "execution by electricity"
    },
    # 458.40: One name: Westinghouse. Brown bought 3 second-hand AC generators.
    {
        "type": "living", "start": 458.40, "in": "cut", "image": "blizzard_ny_snow1",
        "label": "New York winter storm, c. 1888", "label_at": 459.0,
        "smoke": [],
        "zoom": 1.09, "pan": 36, "dark": 0.15, "mode": "bw", "ambience": "wind"
    },
    # 468.56: Coining a new verb: TO BE WESTINGHOUSED
    {
        "type": "plates", "start": 468.56, "in": "bfly",
        "plates": [{"img": "blizzard_ny_snow2"}],
        "card": {
            "head": "TO BE WESTINGHOUSED", "at": 469.2,
            "lines": [
                "Edison campaigned to coin a new verb",
                "for being executed by alternating current."
            ]
        }
    },
    # 476.14: August 6, 1890, Auburn Prison -> THE FILM'S ONE 'grid' FLASH!
    {
        "type": "year", "start": 476.14, "in": "grid", "image": "blizzard_holyoke",
        "year": {
            "text": "1890", "at": 477.1, "side": "left",
            "info": ["AUGUST 6, 1890 · AUBURN PRISON", "First execution by electric chair"]
        },
        "foot": "After the Great Blizzard of 1888, Holyoke, Massachusetts."
    },
    # 482.76: Botched execution illustration in small respectful postcard frame
    {
        "type": "postcard", "start": 482.76, "in": "blurwash", "layout": "hero_left",
        "photos": [{"img": "kemmler_illu", "label": "Le Petit Parisien, 1890"}],
        "lines": [
            {"text": ["Two surges of current."], "at": 485.4},
            {"text": ["Eight agonizing minutes."], "at": 487.3}
        ],
        "fg_text": "auburn prison"
    },
    # 490.92: "an awful spectacle, far worse than hanging"
    {
        "type": "title", "start": 490.92, "in": "bfly",
        "title": "AN AWFUL SPECTACLE", "sub": "far worse than hanging",
        "at": 491.2, "sub_at": 493.2
    },
    # 495.34: Westinghouse appalled: "done better using an axe"
    {
        "type": "living", "start": 495.34, "in": "cut", "image": "blizzard_wash_st",
        "label": "Keene, New Hampshire, 1888", "label_at": 495.9,
        "smoke": [],
        "zoom": 1.08, "pan": -30, "dark": 0.16, "mode": "bw", "ambience": "wind"
    },
    # 502.38: Brief moment smear campaign seemed to work; Wall Street nervous
    {
        "type": "postcard", "start": 502.38, "in": "blurwash", "layout": "hero_center",
        "photos": [{"img": "blizzard_west_st", "label": "Keene, New Hampshire, 1888"}],
        "lines": [
            {"text": ["Wall Street grew nervous."], "at": 506.8},
            {"text": ["Westinghouse written off."], "at": 510.2}
        ]
    },
    # 509.36: Stage too big for rumors to hide
    {
        "type": "living", "start": 511.88, "in": "cut", "image": "blizzard_horse_team",
        "label": "After the storm, March 1888", "label_at": 512.4,
        "smoke": [],
        "zoom": 1.08, "pan": 36, "dark": 0.10, "mode": "bw", "ambience": "wind"
    },

    # ==================== ACT IV: THE WHITE CITY (517.68 - 620.26) ====================
    # 517.68: TITLE HIT: CHICAGO, 1893
    {
        "type": "title", "start": 517.68, "in": "bfly",
        "title": "CHICAGO, 1893", "sub": "the White City",
        "at": 517.9, "sub_at": 519.2
    },
    # 521.28: Monument to American progress
    {
        "type": "living", "start": 521.28, "in": "cut", "image": "fair_peristyle",
        "label": "Court of Honor, Chicago, 1893", "label_at": 521.8,
        "smoke": [],
        "zoom": 1.08, "pan": 40, "dark": 0.04, "mode": "sepia", "ambience": "wind"
    },
    # 524.80: 400th anniversary of Columbus's voyage
    {
        "type": "postcard", "start": 524.80, "in": "blurwash", "layout": "hero_left",
        "photos": [
            {"img": "fair_peristyle_16", "label": "Peristyle, Chicago, 1893"},
            {"img": "fair_macmonnies", "label": "MacMonnies Fountain, 1893"}
        ],
        "lines": [
            {"text": ["400th anniversary"], "at": 525.7},
            {"text": ["of Columbus's voyage."], "at": 527.1}
        ]
    },
    # 529.48: Organizers planned to call it the White City
    {
        "type": "living", "start": 529.48, "in": "cut", "image": "fair_elec_sw",
        "label": "Electricity Building, 1893", "label_at": 530.0,
        "smoke": [],
        "zoom": 1.08, "pan": -32, "dark": 0.03, "mode": "bw", "ambience": "wind"
    },
    # 532.0: 200 neoclassical palaces rising from Lake Michigan
    {
        "type": "postcard", "start": 532.0, "in": "blurwash", "layout": "hero_center",
        "photos": [
            {"img": "fair_admin_23", "label": "Administration Building"},
            {"img": "fair_elec_bldg_1892", "label": "Electricity Building, 1892"}
        ],
        "lines": [
            {"text": ["200 white palaces"], "at": 532.3},
            {"text": ["on Lake Michigan."], "at": 534.3}
        ]
    },
    # 535.44: Draped in white plaster
    {
        "type": "living", "start": 535.44, "in": "cut", "image": "fair_admin_wooded",
        "label": "View from Wooded Island, 1893", "label_at": 536.0,
        "smoke": [],
        "zoom": 1.08, "pan": -36, "dark": 0.03, "mode": "bw", "ambience": "wind"
    },
    # 538.40: more electric lights than any single city on earth
    {
        "type": "plates", "start": 538.40, "in": "bfly",
        "plates": [
            {"img": "fair_ag_boat"},
            {"img": "fair_mines_north"}
        ],
        "card": {
            "head": "THE ILLUMINATED CITY", "at": 538.7,
            "lines": [
                "More electric lights than any single city",
                "on Earth had ever seen."
            ]
        }
    },
    # 542.10: Worth a fortune and far more in prestige
    {
        "type": "postcard", "start": 542.10, "in": "blurwash", "layout": "hero_left",
        "photos": [
            {"img": "fair_arnold_10", "label": "Court basin, Chicago, 1893"},
            {"img": "fair_arnold_12", "label": "Looking south on Lagoon"}
        ],
        "lines": [
            {"text": ["Worth a fortune"], "at": 544.0},
            {"text": ["and more in prestige."], "at": 545.2}
        ]
    },
    # 547.36: Brutal merger by JP Morgan creating General Electric
    {
        "type": "plates", "start": 547.36, "in": "bfly",
        "plates": [
            {"img": "ge_shops_1896"},
            {"img": "steinmetz", "ring_at": 554.0}
        ],
        "card": {
            "head": "GENERAL ELECTRIC, 1892", "at": 548.0,
            "lines": [
                "Edison's empire merged into General Electric",
                "in a Wall Street deal engineered by J. P. Morgan."
            ]
        }
    },
    # 556.34: GE bid roughly $1 million
    {
        "type": "living", "start": 556.34, "in": "cut", "image": "ge_aerial_1896",
        "label": "GE Shops, Schenectady, N.Y., 1896", "label_at": 556.9,
        "smoke": [[540, 420, 0.75]],
        "zoom": 1.08, "pan": 32, "dark": 0.05, "mode": "bw", "ambience": "wind"
    },
    # 562.22: Westinghouse bid $399,000
    {
        "type": "plates", "start": 562.22, "in": "bfly",
        "plates": [
            {"img": "fair_elec_28"},
            {"img": "fair_elec_tower", "ring_at": 565.5}
        ],
        "card": {
            "head": "THE FINAL BID", "at": 563.0,
            "lines": [
                "General Electric bid roughly $1,000,000.",
                "George Westinghouse bid $399,000 — and won."
            ]
        }
    },
    # 568.56: Won contract; sued over patented lightbulb
    {
        "type": "living", "start": 568.56, "in": "cut", "image": "fair_elec_int_30",
        "label": "Inside Electricity Building, 1893", "label_at": 569.1,
        "smoke": [],
        "zoom": 1.08, "pan": -36, "dark": 0.04, "mode": "bw", "ambience": "wind"
    },
    # 574.74: Westinghouse invented two-piece stopper lamp in time for opening night
    {
        "type": "postcard", "start": 574.74, "in": "blurwash", "layout": "hero_left",
        "photos": [
            {"img": "fair_dynamos_lens", "label": "Exhibition dynamos"},
            {"img": "fair_elec_int_whj", "label": "Electricity Building hall"}
        ],
        "lines": [
            {"text": ["Two-piece stopper lamp"], "at": 577.7},
            {"text": ["ready for opening night."], "at": 579.0}
        ]
    },
    # 581.08: May 1, 1893 — Grover Cleveland
    {
        "type": "year", "start": 581.08, "in": "cut", "image": "fair_court_honor",
        "year": {
            "text": "1893", "at": 582.3, "side": "right",
            "info": ["MAY 1, 1893 · OPENING NIGHT", "100,000 bulbs ignite the White City"]
        },
        "foot": "World's Columbian Exposition, Chicago, 1893."
    },
    # 584.16: President Grover Cleveland pressed a golden telegraph key
    {
        "type": "postcard", "start": 584.16, "in": "blurwash", "layout": "hero_center",
        "photos": [
            {"img": "grover_cleveland", "label": "President Grover Cleveland"},
            {"img": "fair_arnold_50", "label": "Electricity Building, 1893"}
        ],
        "lines": [
            {"text": ["A golden telegraph key."], "at": 585.8},
            {"text": ["100,000 bulbs roar on."], "at": 589.1}
        ]
    },
    # 591.68: Across the lagoon, searchlights swept the clouds
    {
        "type": "living", "start": 591.68, "in": "cut", "image": "fair_ag_night",
        "label": "Agricultural Building at night, 1893", "label_at": 592.2,
        "smoke": [],
        "zoom": 1.09, "pan": 36, "dark": 0.04, "mode": "sepia", "ambience": "wind"
    },
    # 596.86: White City glowed like something dropped out of the sky
    {
        "type": "postcard", "start": 596.86, "in": "blurwash", "layout": "wide_portrait",
        "photos": [
            {"img": "fair_grand_court_night", "label": "Grand Court at night, 1893"},
            {"img": "fair_admin_night", "label": "Administration Building"}
        ],
        "lines": [
            {"text": ["Dropped out of the sky."], "at": 598.4}
        ]
    },
    # 600.82: 27 million visitors walked through over next 6 months
    {
        "type": "living", "start": 600.82, "in": "cut", "image": "fair_ag_18",
        "label": "Grand Basin crowds, Chicago, 1893", "label_at": 601.3,
        "smoke": [],
        "zoom": 1.08, "pan": 32, "dark": 0.04, "mode": "bw", "ambience": "wind"
    },
    # 603.84: Six months across the lagoon & palaces
    {
        "type": "postcard", "start": 603.84, "in": "blurwash", "layout": "hero_left",
        "photos": [
            {"img": "fair_boston_night", "label": "Fair illumination, 1893"},
            {"img": "fair_elec_launch", "label": "Electric launch on lagoon"}
        ],
        "lines": [
            {"text": ["27 million visitors."], "at": 604.0}
        ]
    },
    # 606.32: Rode the world's first Ferris wheel
    {
        "type": "living", "start": 606.32, "in": "cut", "image": "fair_ferris_1893",
        "label": "First Ferris wheel, Chicago, 1893", "label_at": 606.7,
        "smoke": [],
        "zoom": 1.08, "pan": 20, "dark": 0.04, "mode": "bw", "ambience": "wind"
    },
    # 609.60: Stared at Tesla's spinning brass egg
    {
        "type": "plates", "start": 609.60, "in": "bfly",
        "plates": [
            {"img": "tesla_egg_photo", "ring_at": 610.8},
            {"img": "tesla_fair_exhibit"}
        ],
        "card": {
            "head": "TESLA'S EGG OF COLUMBUS", "at": 609.9,
            "lines": [
                "A brass egg spun upright by a rotating magnetic",
                "field — proof of alternating current in motion."
            ]
        }
    },
    # 614.24: Alternating current wasn't a monster. It was the future.
    {
        "type": "living", "start": 614.24, "in": "cut", "image": "fair_chicago_day",
        "label": "Chicago Day illumination, 1893", "label_at": 614.7,
        "smoke": [],
        "zoom": 1.09, "pan": 24, "dark": 0.04, "mode": "sepia", "ambience": "wind"
    },

    # ==================== EPILOGUE: THE GRID (620.26 - 666.0) ====================
    # 620.26: November 1896 — Niagara Falls
    {
        "type": "year", "start": 620.26, "in": "cut", "image": "niagara_mill_1900",
        "year": {
            "text": "1896", "at": 622.2, "side": "right",
            "info": ["NOVEMBER 1896 · NIAGARA FALLS", "22 miles of AC power to Buffalo"]
        },
        "foot": "Niagara Falls mill district, American shore, c. 1900."
    },
    # 626.32: Harnessing the roaring power of Niagara Falls
    {
        "type": "living", "start": 626.32, "in": "cut", "image": "niagara_mist",
        "label": "Niagara Falls, New York", "label_at": 626.8,
        "smoke": [],
        "zoom": 1.08, "pan": -24, "dark": 0.04, "mode": "bw", "ambience": "wind"
    },
    # 629.58: Transmitting 22 miles to light Buffalo
    {
        "type": "postcard", "start": 629.58, "in": "blurwash", "layout": "hero_left",
        "photos": [
            {"img": "niagara_generators", "label": "Westinghouse generators"},
            {"img": "niagara_turbine", "label": "Niagara water turbine"}
        ],
        "lines": [
            {"text": ["22 miles to Buffalo."], "at": 632.0},
            {"text": ["Adams Power Station."], "at": 633.6}
        ]
    },
    # 635.58: The current war was over — Buffalo lit up
    {
        "type": "living", "start": 635.58, "in": "cut", "image": "buffalo_lafayette",
        "label": "Lafayette Square, Buffalo, N.Y.", "label_at": 636.0,
        "smoke": [],
        "zoom": 1.08, "pan": 36, "dark": 0.04, "mode": "sepia", "ambience": "wind"
    },
    # 637.60: Buffalo streets glowing (brief plates)
    {
        "type": "plates", "start": 637.60, "in": "bfly",
        "plates": [
            {"img": "buffalo_swan"},
            {"img": "niagara_adams_ext2"}
        ],
        "card": {
            "head": "THE WAR WAS OVER", "at": 637.9,
            "lines": [
                "Alternating current had conquered long distance",
                "from Niagara Falls to Buffalo."
            ]
        }
    },
    # 639.68: Hundreds of miles from dams, turbines, reactors
    {
        "type": "postcard", "start": 639.68, "in": "blurwash", "layout": "hero_center",
        "photos": [
            {"img": "grid_towers", "label": "High-voltage AC lines"},
            {"img": "grid_tower_auburn", "label": "Transmission grid"}
        ],
        "lines": [
            {"text": ["AC won the grid."], "at": 640.0},
            {"text": ["Into every home."], "at": 643.8}
        ]
    },
    # 646.80: Yet direct current never truly disappeared
    {
        "type": "living", "start": 646.80, "in": "cut", "image": "niagara_adams_ext1",
        "label": "Adams Station Power Plant", "label_at": 647.3,
        "smoke": [],
        "zoom": 1.08, "pan": 34, "dark": 0.08, "mode": "bw", "ambience": "none"
    },
    # 652.16: Every smartphone, laptop, solar panel...
    {
        "type": "postcard", "start": 652.16, "in": "blurwash", "layout": "hero_left",
        "photos": [
            {"img": "modern_solar", "label": "DC solar array"},
            {"img": "modern_ev", "label": "DC fast charging"}
        ],
        "lines": [
            {"text": ["Phones, laptops, solar"], "at": 653.5},
            {"text": ["run on Edison's DC."], "at": 657.0}
        ]
    },
    # 658.48: ...EV battery, converted down from Tesla and Westinghouse's AC
    {
        "type": "living", "start": 658.48, "in": "cut", "image": "ev_station",
        "label": "Modern DC fast charging", "label_at": 658.9,
        "smoke": [],
        "zoom": 1.07, "pan": -28, "dark": 0.08, "mode": "sepia", "ambience": "none",
        "title": {"text": "TWO CURRENTS, ONE WORLD", "at": 659.4},
        "darken_at": 661.2
    },
    # Endcard
    {
        "type": "endcard", "start": 662.80, "in": "tvoff",
        "title": "THE CURRENT WAR",
        "sub": "Edison · Westinghouse · Tesla"
    }
]

cfg = {
    "title": "The Current War",
    "voiceover": "voiceover.mp3",
    "duration": DURATION,
    "stamp": ["NEW YORK", "1882"],
    "music": {
        "epic_from": 439.60,
        "silence": [
            [79.15, 79.75],
            [160.50, 161.08],
            [387.60, 388.20],
            [517.05, 517.62]
        ]
    },
    "music_db": 0,
    "shots": shots
}

# ==================== STRICT VALIDATION ====================
errors = []

# 1. Monotonic timestamps & min duration
for i, s in enumerate(shots):
    end = shots[i+1]["start"] if i+1 < len(shots) else DURATION
    dur = end - s["start"]
    if dur < 1.5:
        errors.append(f"Shot {i} ({s['type']}) too short: {dur:.2f}s")
    if i == 0 and s["start"] != 0.0:
        errors.append("Shot 0 must start at 0.0")
    if i > 0 and s["start"] <= shots[i-1]["start"]:
        errors.append(f"Shot {i} start {s['start']} <= prev {shots[i-1]['start']}")

# 2. No consecutive same type (except desk -> living)
for i in range(1, len(shots)):
    if shots[i]["type"] == shots[i-1]["type"]:
        errors.append(f"Consecutive same type at shots {i-1}->{i}: {shots[i]['type']}")
if shots[0]["type"] != "desk" or shots[1]["type"] != "living":
    errors.append("First two shots must be desk -> living")
if shots[0]["target"] != shots[1]["image"]:
    errors.append("Shot 0 desk.target must equal Shot 1 living.image")

# 3. Single grid transition, single tvoff on endcard
grids = [i for i, s in enumerate(shots) if s.get("in") == "grid"]
if len(grids) != 1:
    errors.append(f"Expected exactly 1 grid transition, got {grids}")
tvoffs = [i for i, s in enumerate(shots) if s.get("in") == "tvoff"]
if tvoffs != [len(shots) - 1] or shots[-1]["type"] != "endcard":
    errors.append(f"tvoff must be only on last endcard shot, got {tvoffs}")

# 4. Unique image enforcement (only desk.target -> shot 1 living allowed to share)
seen = {}
def check_img(k, who, allow_dup=False):
    if k not in DIMS:
        errors.append(f"Missing image '{k}' in {who}")
        return
    if k in seen and not allow_dup:
        errors.append(f"Duplicate image '{k}' in {who} (already in {seen[k]})")
    seen[k] = who

for i, s in enumerate(shots):
    t = s["type"]
    if t == "desk":
        for p in s.get("prints", []):
            check_img(p, f"shot{i}.desk.print")
        check_img(s["target"], f"shot{i}.desk.target")
    elif t == "living":
        check_img(s["image"], f"shot{i}.living", allow_dup=(i == 1 and s["image"] == shots[0]["target"]))
        w, h = DIMS[s["image"]]
        if w < h:
            errors.append(f"Portrait image '{s['image']}' ({w}x{h}) in living shot {i}")
    elif t == "year":
        check_img(s["image"], f"shot{i}.year")
        w, h = DIMS[s["image"]]
        if w < h:
            errors.append(f"Portrait image '{s['image']}' ({w}x{h}) in year shot {i}")
    elif t == "postcard":
        for p in s["photos"]:
            check_img(p["img"], f"shot{i}.postcard")
        if len(s.get("lines", [])) > 2:
            errors.append(f"Postcard shot {i} has >2 lines")
        for ln in s.get("lines", []):
            txt = ln["text"] if isinstance(ln["text"], list) else [ln["text"]]
            for line in txt:
                if len(line) > 25:
                    errors.append(f"Postcard shot {i} line too long ({len(line)}): {line!r}")
    elif t == "plates":
        for p in s["plates"]:
            check_img(p["img"], f"shot{i}.plates")
        for line in s.get("card", {}).get("lines", []):
            if len(line) > 60:
                errors.append(f"Plates shot {i} card line too long ({len(line)}): {line!r}")
    elif t == "title" and s.get("plate"):
        check_img(s["plate"], f"shot{i}.title.plate")

if errors:
    print("VALIDATION ERRORS:")
    for e in errors:
        print("  -", e)
    raise SystemExit(1)

out_path = os.path.join(PROJ, "shots.json")
with open(out_path, "w") as f:
    json.dump(cfg, f, indent=2)

durs = [(shots[i+1]["start"] if i+1 < len(shots) else DURATION) - shots[i]["start"] for i in range(len(shots))]
from collections import Counter
types = Counter(s["type"] for s in shots)
unused = sorted(set(DIMS.keys()) - set(seen.keys()))
print(f"OK! Wrote {out_path}")
print(f"Shots: {len(shots)} | Avg dur: {sum(durs)/len(durs):.2f}s | Min: {min(durs):.2f}s | Max: {max(durs):.2f}s")
print(f"Types: {dict(types)}")
print(f"Unique images used: {len(seen)} / {len(DIMS)} | Unused: {unused}")
print("Shots > 9s:", [(i, shots[i]['type'], round(durs[i],2)) for i in range(len(shots)) if durs[i] > 9.0])
