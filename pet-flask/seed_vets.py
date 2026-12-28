import sys
from app import app, db, Vet, slugify

arg = sys.argv[1] if len(sys.argv) > 1 else "06600"
if not arg.isdigit():
    sys.exit("Usage: python seed_vets.py 06600   (use your own 5-digit zipcode)")
base = int(arg)

# (name, clinic, address, phone, schedule, specialist, zip_offset)
VETS = [
    ("Mariana Silva Miranda","Vetalia centro veterinario","Cto. Cirujanos 17A, Cd. Satélite, 53100 Naucalpan de Juárez, Méx", "+52 56 13033534", "Mon-Sun 10:00-20:00", "General", 46500),
    ("Dafne Escobedo Bolaños","Vetalia centro veterinario","Cto. Cirujanos 17A, Cd. Satélite, 53100 Naucalpan de Juárez, Méx", "+52 56 13033534", "Mon-Sun 10:00-20:00", "General", 46500),
    ("Alejandra Barajas","Vetalia centro veterinario","Cto. Cirujanos 17A, Cd. Satélite, 53100 Naucalpan de Juárez, Méx", "+52 56 13033534", "Mon-Sun 10:00-20:00", "General", 46500),
    ("Multiple veterinarians", "Hospital Veterinario Xolo", "Pasillo 3 Local 13 Mercado México Nuevo, Avenida Presidente Adolfo López Mateos, México Nuevo, 52966","+52 55 34624984","Mon-Sun 0:00-23:59", "General", 46366),
    ("Multiple veterinarians", "Veterinaria Kan", "Esquina con, Av.Océano Pacífico, C. Mar de Java, Segunda Sección, Lomas Lindas, 52947 Cdad. López Mateos, Méx.", "+52 55 70416770", "Mon-Sun 0:00-23:59", "General", 46347),
    ("Multiple veterinarians", "Veterinaria MediPet", "Av. Océano Pacífico No.423, Lomas Lindas, 52947 Cdad. López Mateos, Méx", "Not available", "Mon-Sat 9:00-18:00 and Sun 11:00-17:00", "General", 46347),
    ("Multiple veterinarians", "Animal Cali", "Av. Uno 134, Lomas Lindas, 52940 Cdad. López Mateos, Méx", "+52 55 62748197", "Mon-Fri 10:30-19:30 and Sun 11:30-18:00", "General", 46340),
    ("Multiple veterinarians", "Hospital Veterinario Dogtor Pet", "Geranio #1 Col, Jardines de Monterrey, 52926 Cdad. López Mateos, Méx", "+52 55 4999 3814", "Mon-Sun 0:00-23:59", "General", 46326),
    ("Multiple veterinarians", "Centro Veterinario Vet Coatl", "C. Viveros de Asís 301-Loc A, Hab Viveros de la Loma, 54080 Tlanepantla, Méx", "+52 55 89864051", "Mon-Fri 10:30-19:30 and Sat 10:30-17:00", "General", 47480),
    ("Multiple veterinarians", "Veterinaria Dog Cat", "Nicolás San Juan 705, Colonia del Valle, Benito Juárez, 03100 Ciudad de México, CDMX", "+52 55 54122555", "Mon-Fri 10:00-18:00", "General", -3500),
    ("Multiple veterinarians", "Shuncu Vet", "C. Riobamba 661, Lindavista, Gustavo A. Madero, 07300 Ciudad de Méx, CDMX", "+52 55 2120 9951", "Mon-Sun 0:00-23:59", "General", 700),
    ("Multiple veterinarians", "Hospital Veterinario Mitla", "C. Mitla 720, Letran Valle, Benito Juárez, 03650, Ciudad de México, CDMX", "+52 55 2347 3079", "Mon-Sun 0:00-23:59", "General", -2950),
    ("Multiple veterinarians", "Hospital Veterinario Pet World 24hrs", "Grand Plaza, Av. Insurgentes 102, El Calvario, 55020 Ecatepec de Morelos, Méx", "+52 55 3933 6433", "Mon-Sun 0:00-23:59", "General", 48420),
    ("Multiple veterinarians", "Farmacia Veterinaria Zamora zona Esmeralda", "Av. Jorge Jiménez Cantú 113, Lomas de Valle Escondido, 52930, Cdad.López Mateos, Méx", "+52 55 10575672", "Mon-Sun 10:00-20:00", "General", 46330),
]

with app.app_context():
    db.create_all()
    new = updated = 0

    for name, clinic, address, phone, schedule, specialist, offset in VETS:
        zip_num = min(99999, max(0, base + offset))
        values = dict(address=address, zipcode=f"{zip_num:05d}", zip_num=zip_num,
                      phone=phone, schedule=schedule, specialist=specialist)
        vet = Vet.query.filter_by(name=name, clinic=clinic).first()
        if vet is None:
            db.session.add(Vet(name=name, clinic=clinic, **values))
            new += 1
        else:
            for key, value in values.items():
                setattr(vet, key, value)
            updated += 1

    db.session.commit()
    print(f"Done: {new} new, {updated} updated (centered on zipcode {base:05d})")

    print("\nPhoto file names (put them in static/img/vets/):")
    for _, clinic, *_ in VETS:
        print(f"  {slugify(clinic)}.jpg")