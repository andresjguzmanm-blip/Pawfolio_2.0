from app import app, db, Meal, slugify

MEALS = {
    ("dog", "underweight"): [
        ("High-calorie adult kibble", "Energy-dense formula with more fat and protein to help regain weight steadily.", 60, 130, "per kg", 1000, 420),
        ("Kibble with a wet food topper", "A spoonful of wet food adds calories and makes meals more appealing for dogs that eat little.", 15, 25, "per 100 g of wet food", 100, None),
        ("Three smaller meals a day", "Splitting the daily amount into more meals can help dogs that leave food in the bowl.", None, None, None, None, None),
    ],
    ("dog", "perfect"): [
        ("Balanced adult kibble", "Complete formula for your dog's life stage. Follow the portion shown on the package.", 40, 105, "per kg", 1000, 360),
        ("Lean chicken, rice and vegetables", "Cooked and unseasoned, boneless. Only occasionally, and never with onion, garlic, grapes or raisins.", None, None, None, None, None),
        ("Kibble mixed with wet food", "Adds variety and moisture. Reduce the kibble a little so the total calories stay the same.", 40, 105, "per kg of kibble", 1000, None),
    ],
    ("dog", "overweight"): [
        ("Weight-management kibble", "Fewer calories and more fiber to keep your dog full. Measure every portion.", 165, 250, "per kg", 1000, 320),
        ("Kibble with green beans", "Plain green beans, cooked or canned without salt, can replace a small part of the kibble for extra bulk.", None, None, None, None, None),
        ("Low-calorie treats", "Carrot sticks or seedless apple slices instead of biscuits. Treats should stay a small part of the day.", None, None, None, None, None),
    ],
    ("dog", "growing"): [
        ("Puppy kibble", "Made for growth, with the right calories and calcium. Large breeds need a large-breed puppy formula.", 60, 145, "per kg", 1000, 400),
        ("Softened puppy kibble", "Mixed with warm water for young puppies still getting used to solid food.", None, None, None, None, None),
        ("Small puppy meals", "Puppies do best with several small meals a day instead of one or two big ones.", None, None, None, None, None),
    ],
    ("cat", "underweight"): [
        ("High-calorie wet food", "Energy-dense, high-protein wet food to help regain weight.", 10, 16, "per 85 g can or pouch", 85, 110),
        ("Energy-dense dry food", "Higher protein and fat formula. Ask your vet if it suits your cat.", 45, 110, "per kg", 1000, 410),
        ("Several small meals", "Cats that eat little often do better with more frequent, smaller portions.", None, None, None, None, None),
    ],
    ("cat", "perfect"): [
        ("Balanced adult wet food", "Complete and balanced, high in animal protein and moisture. Follow the label portion.", 10, 16, "per 85 g can or pouch", 85, 90),
        ("Balanced adult dry food", "Convenient and complete. Keep fresh water always available.", 45, 110, "per kg", 1000, 370),
        ("Wet and dry mix", "Combines moisture and crunch. Count both when measuring the daily amount.", None, None, None, None, None),
    ],
    ("cat", "overweight"): [
        ("Weight-control wet food", "Portion-controlled, high-protein and lower in calories. Wet food helps cats feel full.", 12, 20, "per 85 g can or pouch", 85, 80),
        ("Weight-control dry food", "Measure it with a scale or cup instead of leaving the bowl full all day.", 70, 180, "per kg", 1000, 330),
        ("Scheduled meals and play", "Replace free feeding with set mealtimes and add short daily play sessions.", None, None, None, None, None),
    ],
    ("cat", "growing"): [
        ("Kitten wet food", "Rich in protein and calories for growth, and easy to eat.", 10, 16, "per 85 g can or pouch", 85, 100),
        ("Kitten dry food", "Complete growth formula. Leave fresh water available.", 60, 130, "per kg", 1000, 400),
        ("Frequent kitten meals", "Kittens need several small meals a day to fuel their growth.", None, None, None, None, None),
    ],
}

with app.app_context():
    db.create_all()
    new = updated = 0

    for (species, status), items in MEALS.items():
        for order, (name, description, pmin, pmax, unit, pack, kcal) in enumerate(items):
            meal = Meal.query.filter_by(species=species, status=status, name=name).first()
            if meal is None:
                db.session.add(Meal(species=species, status=status, name=name,
                                    description=description, sort_order=order,
                                    price_min=pmin, price_max=pmax, price_unit=unit,
                                    pack_grams=pack, kcal_per_100g=kcal))
                new += 1
            else:
                meal.description = description
                meal.sort_order = order
                meal.price_min = pmin
                meal.price_max = pmax
                meal.price_unit = unit
                meal.pack_grams = pack
                meal.kcal_per_100g = kcal
                updated += 1

    db.session.commit()
    print(f"Done: {new} new, {updated} updated")

    print("\nPhoto file names (put them in static/img/meals/):")
    for (species, status), items in MEALS.items():
        for name, *_ in items:
            print(f"  {species}-{slugify(name)}.jpg")