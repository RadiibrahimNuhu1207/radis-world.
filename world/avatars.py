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
    ("o-lion", "orig", "Lion"), ("o-elephant", "orig", "Elephant"), ("o-giraffe", "orig", "Giraffe"),
    ("o-zebra", "orig", "Zebra"), ("o-leopard", "orig", "Leopard cub"), ("o-owl", "orig", "Owl"),
    ("o-robot", "orig", "Robot"), ("o-astronaut", "orig", "Astronaut"), ("o-baobab", "orig", "Baobab"),
    ("o-drum", "orig", "Drum"), ("o-moon", "orig", "Moon"), ("o-chameleon", "orig", "Chameleon"),
]
AVATAR_IDS = {a[0] for a in AVATARS}
