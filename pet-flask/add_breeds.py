from app import app, db, Breed

NEW_BREEDS = [
    ("dog", "Rottweiler", 36, 59),
    ("dog", "Boxer", 25, 36),
    ("dog", "Dachshund (Standard)", 7, 14.5),
    ("dog", "Dachshund (Miniature)", 3.5, 5),
    ("dog", "Yorkshire Terrier", 1.8, 3.2),
    ("dog", "French Bulldog", 7, 13),
    ("dog", "Shih Tzu", 4, 8),
    ("dog", "Doberman", 27, 45),
    ("dog", "Great Dane", 50, 79),
    ("dog", "Pomeranian", 1.4, 3.2),
    ("dog", "Border Collie", 14, 20),
    ("dog", "Boston Terrier", 4.5, 11),
    ("dog", "Bernese Mountain Dog", 32, 52),
    ("dog", "Samoyed", 16, 30),
    ("dog", "Saint Bernard", 50, 90),
    
    ("cat", "Ragdoll", 4.5, 9),
    ("cat", "Russian Blue", 3.2, 5.4),
    ("cat", "Abyssinian", 2.7, 4.5),
    ("cat", "Scottish Fold", 2.7, 5.9),
    ("cat", "Birman", 2.7, 5.4),
    ("cat", "American Shorthair", 2.7, 6.8),
    ("cat", "Norwegian Forest Cat", 5, 9),
    ("cat", "Siberian", 3.6, 7.7),
]

with app.app_context():
    db.create_all()
    new = updated = 0

    for species, name, lo, hi in NEW_BREEDS:
        breed = Breed.query.filter_by(species=species, name=name).first()
        if breed is None:
            db.session.add(Breed(species=species, name=name,
                                 min_weight_kg=lo, max_weight_kg=hi))
            new += 1
        else:
            breed.min_weight_kg = lo
            breed.max_weight_kg = hi
            updated += 1

    db.session.commit()
    print(f"Done: {new} new, {updated} updated")