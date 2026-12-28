from app import app, db, VaccineType

VACCINES = [
    ("dog", "Distemper / Parvo / Adeno (DHPP)", True, 8, 4, 16, 12, 36),
    ("dog", "Rabies", True, 12, None, None, 12, 12),
    ("dog", "Leptospirosis", False, 12, 4, 16, 12, 12),
    ("cat", "Feline triple (FVRCP)", True, 8, 4, 16, 12, 36),
    ("cat", "Rabies", True, 12, None, None, 12, 12),
    ("cat", "FeLV (feline leukemia)", False, 8, 4, 12, 12, 24),
]

with app.app_context():
    db.create_all()
    new = updated = 0

    for order, (species, name, core, first, interval, until, first_b, booster) in enumerate(VACCINES):
        vt = VaccineType.query.filter_by(species=species, name=name).first()
        values = dict(core=core, first_age_weeks=first,
                      series_interval_weeks=interval, series_until_weeks=until,
                      first_booster_months=first_b, booster_months=booster,
                      sort_order=order)
        if vt is None:
            db.session.add(VaccineType(species=species, name=name, **values))
            new += 1
        else:
            for key, value in values.items():
                setattr(vt, key, value)
            updated += 1

    db.session.commit()
    print(f"Done: {new} new, {updated} updated")