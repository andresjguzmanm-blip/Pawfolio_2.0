from app import app, db, Breed, slugify

BREEDS_DATA= [
    ("dog", "Labrador Retriever", 25, 36),
    ("dog", "Golden Retriever", 25, 34),
    ("dog", "German Shepherd", 22, 40),
    ("dog", "Bulldog", 18, 25),
    ("dog", "Poodle (Toy)", 2, 4),
    ("dog", "Poodle (Miniature)", 4, 8),
    ("dog", "Poodle (Standard)", 18, 32),
    ("dog", "Chihuahua", 1.5, 3),
    ("dog", "Pug", 6, 9),
    ("dog", "Siberian Husky", 16, 27),
    ("dog", "Beagle", 9, 14),
    ("dog", "Schnauzer (Miniature)", 5, 9),
    ("dog", "Schnauzer (Standard)", 14, 23),
    ("dog", "Schnauzer (Giant)", 25, 45),
    ("dog", "Mixed Breed", None, None),
    ("dog", "Other", None, None),

    ("cat", "Siamese", 2.5, 6),
    ("cat", "Persian", 3, 6),
    ("cat", "Maine Coon", 4, 9),
    ("cat", "Bengal", 3.5, 7),
    ("cat", "Angora", 2.5, 5),
    ("cat", "Sphynx", 3, 5.5),
    ("cat", "British Shorthair", 3.5, 8),
    ("cat", "Mixed Breed", None, None),
    ("cat", "Other", None, None),
]

with app.app_context():
    db.create_all()
    new = updates = 0

    for species, name, lo, hi in BREEDS_DATA:
        breed = Breed.query.filter_by(species=species, name=name). first()
        if breed is None:
            db.session.add(Breed(species=species, name=name, min_weight_kg=lo, max_weight_kg=hi))
            new += 1

        else:
            breed.min_weight_kg= lo
            breed.max_weight_kg = hi
            updates += 1

    db.session.commit()
    print(f"Ready: {new} news, {updates} updates")
