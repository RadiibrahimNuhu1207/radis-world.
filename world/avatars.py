"""Profile pictures members can choose. Images live in static/world/avatars/<id>.webp.
"story": characters from Radi's own stories. "orig": original Radi's World avatars."""
AVATARS = [
    # (id, group, name)
    ("s-denzel", "story", "Denzel"), ("s-genevieve", "story", "Genevieve"), ("s-makila", "story", "Queen Makila"),
    ("s-jabulani", "story", "King Jabulani"), ("s-mateso", "story", "Mateso"), ("s-nyai-roro", "story", "Nyai Roro"),
    ("s-wekesa", "story", "Wekesa"), ("s-kafele", "story", "Kafele"), ("s-shida", "story", "Shida"),
    ("s-jengo", "story", "Jengo"), ("s-prof-malick", "story", "Prof. Malick"), ("s-kapimpa", "story", "Kapimpa"),
    ("s-mariam", "story", "Mariam"), ("s-mwalimu", "story", "Mwalimu"), ("s-bibi", "story", "Bibi"),
    ("s-shardia", "story", "Shardia"), ("s-king-sense", "story", "King of Sense"), ("s-bwana-hoi", "story", "Bwana Hoi"),
    ("s-zawadi", "story", "Zawadi"), ("o-listener", "orig", "Little listener"), ("o-fisherman", "orig", "Old fisherman"),
    ("o-lion", "animals", "Lion"), ("o-elephant", "animals", "Elephant"), ("o-giraffe", "animals", "Giraffe"),
    ("o-zebra", "animals", "Zebra"), ("o-leopard", "animals", "Leopard cub"), ("o-owl", "animals", "Owl"),
    ("o-robot", "orig", "Robot"), ("o-astronaut", "orig", "Astronaut"), ("o-baobab", "orig", "Baobab"),
    ("o-drum", "orig", "Drum"), ("o-moon", "orig", "Moon"), ("o-chameleon", "animals", "Chameleon"),
]
AVATARS += [
    ("o-hippo", "animals", "Hippo"), ("o-rhino", "animals", "Rhino"), ("o-cheetah", "animals", "Cheetah"),
    ("o-monkey", "animals", "Monkey"), ("o-gorilla", "animals", "Gorilla"), ("o-flamingo", "animals", "Flamingo"),
    ("o-crocodile", "animals", "Crocodile"), ("o-ostrich", "animals", "Ostrich"), ("o-buffalo", "animals", "Buffalo"),
    ("o-tortoise", "animals", "Tortoise"), ("o-eagle", "animals", "Fish eagle"), ("o-meerkat", "animals", "Meerkat"),
]
AVATARS += [
    ("n-griot", "new", "Young griot"), ("n-footballer", "new", "Footballer"), ("n-astronaut", "new", "Astronaut"),
    ("n-doctor", "new", "Doctor"), ("n-mama", "new", "Market mama"), ("n-dj", "new", "DJ"),
    ("n-pilot", "new", "Pilot"), ("n-babu", "new", "Babu storyteller"), ("n-scientist", "new", "Scientist"),
    ("n-fisher", "new", "Fisherman"), ("n-dancer", "new", "Dancer"), ("n-inventor", "new", "Inventor"),
]
AVATARS.sort(key=lambda a: ["story", "new", "animals", "orig"].index(a[1]))
AVATAR_IDS = {a[0] for a in AVATARS}
