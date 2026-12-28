from app import app, Breed, slugify

with app.app_context():
    for b in Breed.query.order_by(Breed.id):
        print(f"{b.species}-{slugify(b.name)}.jpg")