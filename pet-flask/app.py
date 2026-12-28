from flask import Flask, render_template, request, redirect, url_for, flash, abort, render_template_string
from flask_sqlalchemy import SQLAlchemy
from flask_login import (LoginManager, UserMixin, login_user, logout_user, login_required, current_user)
from werkzeug.security import generate_password_hash, check_password_hash
import re
from sqlalchemy.exc import IntegrityError
import os
import certifi
from sqlalchemy.engine import URL
from dotenv import load_dotenv
from datetime import date, datetime, timedelta
import uuid
import unicodedata
from PIL import Image, ImageOps, UnidentifiedImageError
import calendar 
from sqlalchemy import func

load_dotenv()

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PHONE_RE = re.compile(r"^\+?[\d\s\-()]{7,20}$")
ZIP_RE = re.compile(r"^[A-Za-z0-9\- ]{4,10}$")

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ["SECRET_KEY"]
app.config["SQLALCHEMY_DATABASE_URI"] = URL.create("mysql+pymysql", username=os.environ["DB_USER"], password=os.environ["DB_PASS"], host=os.environ["DB_HOST"], port=int(os.environ.get("DB_PORT", 4000)), database=os.environ.get("DB_NAME", "pawfolio"), query={"charset": "utf8mb4"})
app.config["SQLALCHEMY_ENGINE_OPTIONS"]= {
    "pool_pre_ping": True,
    "pool_recycle": 280,
    "connect_args": {
        "ssl_ca": certifi.where(),
        "ssl_verify_cert": True,
        "ssl_verify_identity": True,
    },
}
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024
Image.MAX_IMAGE_PIXELS=25_000_000

UPLOAD_DIR = os.path.join(app.static_folder, "uploads", "pets")
PLACEHOLDER = "img/pet-placeholder.svg"
ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP"}

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = "login" 

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    first_name = db.Column(db.String(50), nullable=False)
    last_name = db.Column(db.String(50), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    phone = db.Column(db.String(20), nullable=False)
    zipcode = db.Column(db.String(10), nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    pets= db.relationship("Pet", backref="owner", lazy=True, cascade="all, delete-orphan")

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

class Pet(db.Model):
    id= db.Column(db.Integer, primary_key=True)
    user_id= db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    breed_id= db.Column(db.Integer, db.ForeignKey("breed.id"), nullable=False)
    name= db.Column(db.String(50), nullable=False)
    age= db.Column(db.Integer, nullable=False)
    gender= db.Column(db.String(10), nullable=False)
    birth_date = db.Column(db.Date, nullable=False)
    photo = db.Column(db.String(64), nullable = True)
    breed = db.relationship("Breed")
    tracks = db.relationship("Track", backref="pet", cascade="all, delete-orphan")
    vaccinations = db.relationship("Vaccination", backref="pet", cascade="all, delete-orphan")

    @property
    def image_path(self):
        return pet_image_path(self)

class Track(db.Model):
    id= db.Column(db.Integer, primary_key=True)
    pet_id = db.Column(db.Integer, db.ForeignKey("pet.id"), nullable=False, index= True)
    weight_kg = db.Column(db.Float, nullable=False)
    size_cm = db.Column(db.Float, nullable= False)
    track_date = db.Column(db.Date, nullable=False)

class Breed(db.Model):
    id= db.Column(db.Integer, primary_key=True)
    species= db.Column(db.String(10), nullable=False)
    name= db.Column(db.String(60), nullable= False)
    min_weight_kg= db.Column(db.Integer, nullable = True)
    max_weight_kg= db.Column(db.Integer, nullable =True)

    __table_args__ = (
        db.UniqueConstraint("species", "name", name="uq_breed_species_name"),
    )

class Meal(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    species = db.Column(db.String(10), nullable=False)
    status= db.Column(db.String(12), nullable=False)
    name = db.Column(db.String(80), nullable=False)
    description = db.Column(db.String(300), nullable=False)
    sort_order = db.Column(db.Integer, nullable= False, default=0)
    price_min = db.Column(db.Integer, nullable=True)
    price_max = db.Column(db.Integer, nullable=True)
    price_unit = db.Column(db.String(40), nullable=True)
    pack_grams = db.Column(db.Integer, nullable=True)
    kcal_per_100g = db.Column(db.Integer, nullable = True)

    __table_args__ = (
        db.UniqueConstraint("species", "status", "name", name="uq_meal"),
    )

    @property
    def image_path(self):
        return meal_image_path(self)
    
class VaccineType(db.Model):
    id= db.Column(db.Integer, primary_key=True)
    species = db.Column(db.String(10), nullable=False)
    name = db.Column(db.String(80), nullable=False)
    core = db.Column(db.Boolean, nullable=False, default=False)
    first_age_weeks = db.Column(db.Integer, nullable=False)
    series_interval_weeks = db.Column(db.Integer, nullable=True)
    series_until_weeks = db.Column(db.Integer, nullable=True)
    first_booster_months = db.Column(db.Integer, nullable=False)
    booster_months = db.Column(db.Integer, nullable=False)
    sort_order = db.Column(db.Integer, nullable=False, default=0)

    __table_args__ =(
        db.UniqueConstraint("species", "name", name="uq_vaccine_type"),
    )

class Vaccination(db.Model):
    id=db.Column(db.Integer, primary_key=True)
    pet_id = db.Column(db.Integer, db.ForeignKey("pet.id"), nullable=False, index=True)
    vaccine_type_id = db.Column(db.Integer, db.ForeignKey("vaccine_type.id"), nullable=True)
    name= db.Column(db.String(80), nullable=False)
    dose = db.Column(db.String(40), nullable=False)
    given_date = db.Column(db.Date, nullable=False)

    vaccine_type = db.relationship("VaccineType")

class Vet(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), nullable=False)
    clinic = db.Column(db.String(80), nullable=False)
    address = db.Column(db.String(160), nullable=False)
    zipcode = db.Column(db.String(10), nullable=False)
    zip_num = db.Column(db.Integer, nullable=False, index=True)
    phone = db.Column(db.String(30), nullable=False)
    schedule =db.Column(db.String(80),nullable=False)
    specialist = db.Column(db.String(60), nullable=False)

    __table_args__ = (
        db.UniqueConstraint("name", "clinic", name="up_vet"),
    )
    @property
    def image_path(self):
        return vet_image_path(self)
    
def slugify(text):
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+","-", text.lower()).strip("-")

def pet_image_path(pet):
    candidates= []
    if pet.photo:
        candidates.append(f"uploads/pets/{pet.photo}")
    slug = f"{pet.breed.species}-{slugify(pet.breed.name)}"
    candidates += [f"img/breeds/{slug}.{ext}" for ext in ("jpg", "jpeg", "png", "webp")]
    for rel in candidates:
        if os.path.isfile(os.path.join(app.static_folder, rel)):
            return rel
    return PLACEHOLDER

def prepare_photo(file_storage):
    try:
        img = Image.open(file_storage.stream)
        if img.format not in ALLOWED_FORMATS:
            raise ValueError("Use a JPG, PNG or WEBP image.")
        img = ImageOps.exif_transpose(img)
        if img.mode != "RGB":
            img = img.convert("RGBA")
            fondo = Image.new("RGB", img.size, (255,255,255))
            fondo.paste(img, mask=img.getchannel("A"))
            img = fondo
        img.thumbnail((1000,1000))
        return img
    except (UnidentifiedImageError, Image.DecompressionBombError, OSError):
        raise ValueError("That file is not a valid image")

def store_photo(img):
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    filename = f"{uuid.uuid4().hex}.jpg"
    img.save(os.path.join(UPLOAD_DIR, filename), "JPEG", quality=85, optimize=True)
    return filename

def remove_photo(filename):
    if filename:
        try:
            os.remove(os.path.join(UPLOAD_DIR, filename))
        except OSError:
            pass
@app.errorhandler(413)
def too_large(e):
    flash("The image is too large (max 5MB)", "error")
    return redirect(url_for("new_pet"))

def meal_image_path(meal):
    base=f"{meal.species}-{slugify(meal.name)}"
    for ext in ("jpg", "jpeg", "png", "webp"):
        rel= f"img/meals/{base}.{ext}"
        if os.path.isfile(os.path.join(app.static_folder, rel)):
            return rel
    return "img/meal-placeholder.svg"

STATUS_TEXT = {
    "underweight": "underweight",
    "perfect": "perfect weight",
    "overweight": "overweight",
    "growing":"still growing",
    "no_reference": "no reference",
}

def get_own_pet_or_404(pet_id):
    pet= db.session.get(Pet, pet_id)
    if pet is None or pet.user_id != current_user.id:
        abort(404)
    return pet

def parse_positive_float(text, max_value):
    try:
        value= float(text.replace(",","."))
    except ValueError:
        return None
    if not 0<value<= max_value:
        return None
    return round(value,2)

def weight_status(pet, weight_kg, on_date):
    if (on_date - pet.birth_date).days < 365:
        return "growing"
    b = pet.breed
    if b.min_weight_kg is None or b.max_weight_kg is None:
        return "no_reference"
    if weight_kg < b.min_weight_kg:
        return "underweight"
    if weight_kg > b.max_weight_kg:
        return "overweight"
    return "perfect"

def build_gauge(breed, weight_kg):
    if breed.min_weight_kg is None or breed.max_weight_kg is None:
        return None
    lo, hi = breed.min_weight_kg, breed.max_weight_kg
    scale_min, scale_max = lo*0.6, hi*1.4

    def pct(x):
        return round(max(0, min(100, (x-scale_min)/ (scale_max-scale_min)*100)), 1)

    return {"lo": pct(lo), "hi": pct(hi), "pos": pct(weight_kg)}

DIET_NOTES = {
    "underweight": "Unexplained weight loss can be a sign of illness. If it continues, see a vet",
    "overweight": "Lose weight gradually. Sudden cuts in food can be harmful, especially for cats. Ask your vet for a plan.",
    "growing": "Puppies and kittens need gorwth formulas. Your vet will tell you when to switch to adult food.",
    "perfect": "Great job! Keep tracking teh weight regularly.",
    "no_reference": "Keep tracking the weight regularly and ask your vet for a healthy weight range.",
}
CURRENCY = "MXN"
PRICES_AS_OF = "Dec 2026"

@app.template_filter("money_range")
def money_range(meal):
    lo, hi = meal.price_min, meal.price_max
    if lo is None or hi is None:
        return None
    return f"${lo:,}" if lo == hi else f"${lo:,}-{hi:,}"

ADULT_FACTORS = {"dog": (1.4,1.8), "cat": (1.2,1.4)}
LOSS_FACTORS = {"dog":(1.0,1.0), "cat": (0.8,0.8)}
MARGIN = 0.10

SIZE_NOTES = {
    ("dog", "toy"): "Toy dogs do best with small kibble and small, frequent meals",
    ("dog", "small"): "Small kibble and small, frequent meals suit small dogs",
    ("dog", "large"): "Large dogs do best with measured portions. Large-breed puppy formulas control growth speed",
    ("dog", "giant"): "Giant dogs do best with measured portions. Large-breed puppy formulas control growth speed",
}

def round5(x):
    return max(5, int(round(x/5)*5))

def round10(x):
    return int(round(x/10)*10)

@app.template_filter("span")
def span(pair):
    lo, hi = pair
    return f"{lo:,g}" if lo == hi else f"{lo:,g}-{hi:,g}"

def rer(kg):
    return 70*kg**0.75

def ideal_weight(breed,fallback_kg):
    if breed.min_weight_kg is not None and breed.max_weight_kg is not None:
        return (breed.min_weight_kg + breed.max_weight_kg)/2
    return fallback_kg

def size_label(species, ref_kg):
    bands = ([(5, "toy"), (10,"small"), (25, "medium"), (45, "large")]
             if species == "dog" else [(4, "small"), (6, "medium")])
    for limit, label in bands:
        if ref_kg <= limit:
            return label
    return "giant" if species == "dog" else "large"

def build_feeding_info(pet, last, status):
    species = pet.breed.species
    weight = last.weight_kg
    age_days = (last.track_date-pet.birth_date).days
    growing = status == "growing"
    has_range = (pet.breed.min_weight_kg is not None and pet.breed.max_weight_kg is not None)
    info = {
        "weight": weight,
        "too_young": age_days < 56,
        "meals_per_days": 4 if age_days < 120 else (3 if age_days < 365 else 2),
        "size": None,
        "size_note": None,
        "ideal": None,
        "kcal": None,
        "far_off": False,
    }

    if has_range:
        info["size"] = size_label(species, ideal_weight(pet.breed, weight))
    elif not growing:
        info["size"] = size_label(species, weight)
    info["size_note"] = SIZE_NOTES.get((species, info["size"]))

    if has_range and not growing:
        b = pet.breed
        info["far_off"] = weight < 0.8 *b.min_weight_kg or weight > 1.25*b.max_weight_kg

    if info["too_young"]:
        return info

    if growing:
        factor = (3.0 if age_days < 120 else 2.0) if species == "dog" else 2.5
        lo_f = hi_f = factor
        base = rer(weight)
    else:
        target = weight
        if status in ("overweight", "underweight"):
            target = ideal_weight(pet.breed, weight)
            info["ideal"] =round(target, 1)
        base = rer(target)
        lo_f, hi_f = LOSS_FACTORS[species] if status == "overweight" else ADULT_FACTORS[species]
    info["kcal"] = (round10(base*lo_f*(1-MARGIN)), round10(base*hi_f*(1+MARGIN)))
    return info

def build_plan(meal, info):
    plan = {"grams": None, "units": None, "cost": None}
    if info["kcal"] is None or not meal.kcal_per_100g:
        return plan
    per_g = meal.kcal_per_100g/100
    g_lo = info["kcal"][0]/per_g
    g_hi = info["kcal"][1]/per_g
    plan["grams"] = (round5(g_lo), round5(g_hi))

    pack = meal.pack_grams
    if pack and pack < 500:
        plan["units"] = (round(g_lo/pack*2)/2, round(g_hi/pack*2)/2)
    if pack and meal.price_min is not None and meal.price_max is not None:
        plan["cost"] = (round10(g_lo/pack*meal.price_min*30), (round10(g_hi/pack*meal.price_max*30)))
    return plan

VACC_STATUS_TEXT ={
    "ok": "up to date",
    "soon": "due soon",
    "overdue": "overdue",
    "start": "ready to start",
    "upcoming": "upcoming",
}

def add_months(d, months):
    year, month = divmod(d.year*12+(d.month-1)+months,12)
    month += 1
    return date(year, month, min(d.day, calendar.monthrange(year,month)[1]))

def when_text(due):
    days = (due-date.today()).days
    if days == 0:
        return "today"
    n = abs(days)
    if n<14:
        amount = f"{n} day{'s' if n != 1 else ''}"
    elif n<60:
        amount=f"{round(n/7)} weeks"
    else: 
        amount = f"{round(n/30.4)} months"
    return f"overdue by {amount}" if days < 0 else f"in {amount}"

def vaccine_schedule(pet, vaccinations):
    today = date.today()
    doses_by_type = {}
    for v in vaccinations:
        if v.vaccine_type_id:
            doses_by_type.setdefault(v.vaccine_type_id, []).append(v.given_date)
    types = (VaccineType.query.filter_by(species=pet.breed.species).order_by(VaccineType.sort_order, VaccineType.id).all())
    rows =[]
    for vt in types:
        doses = sorted(doses_by_type.get(vt.id, []))
        if not doses and not vt.core:
            continue
        if not doses:
            due = pet.birth_date + timedelta(weeks=vt.first_age_weeks)
            status = "start" if due <= today else "upcoming"
        else:
            last = doses[-1]
            weeks_at_last = (last-pet.birth_date).days/7
            in_series = bool(vt.series_interval_weeks and vt.series_until_weeks and weeks_at_last < vt.series_until_weeks)

            if in_series:
                due = last + timedelta(weeks=vt.series_interval_weeks)
            else:
                adult_doses = [d for d in doses if vt.series_until_weeks is None or (d-pet.birth_date).days/7>= vt.series_until_weeks]
                months = vt.first_booster_months if len(adult_doses) <= 1 else vt.booster_months
                due = add_months(last, months)

            if due < today:
                status = "overdue"
            elif due <= today +timedelta(days=30):
                status = "soon"
            else: 
                status= "ok"
        rows.append({"type": vt, "due": due, "status": status, "doses": len(doses), "when": when_text(due)})

        return rows

def check_age(pet):
    days = (date.today()-pet.birth_date).days
    if days <0:
        return None
    weeks = days//7
    word = "puppy" if pet.breed.species == "dog" else "kitten"
    if days <112:
        label = f"{weeks} weeks old"
        note = f"Still a {word}: core vaccines are given every 4 weeks until week 16"
    elif days<365:
        label = f"{round(days/30.4)} months old"
        note = "Boosters usually come at 6 to 12 months of age."
    else:
        years =days//365
        label = f"{years} year{'s' if years != 1 else ''} old"
        note = "Adult: boosters range from every year to every 3 years, depending on the vaccine"
    return {"days": days, "weeks": weeks, "label": label, "note": note}

def validate_vaccine_form(pet, types, form):
    errors = []
    vtype = None
    name= ""
    if form["vaccine"] == "other":
        name = form["other_name"]
        if not 1<= len(name) <= 80:
            errors.append("Write the name of the vaccine")
    else:
        if form["vaccine"].isdigit():
            vtype = next((t for t in types if t.id == int(form["vaccine"])), None)
        if vtype is None:
            errors.append("Choose a vaccine from the list")
        else: 
            name =vtype.name
    if not 1 <= len(form["dose"]) <=40:
        errors.append("Write the dose (for example: 1ml)")
    given =None
    try:
        given = datetime.strptime(form["given_date"], "%Y-%m-%d").date()
        if given > date.today():
            errors.append("The date cannot be in the future")
        elif given < pet.birth_date:
            errors.append("The date cannot be before your pet birth")
    except ValueError:
        errors.append("The data is not valid")

    if not errors:
        duplicate = Vaccination.query.filter_by(pet_id=pet.id, name=name, given_date=given).first()
        if duplicate:
            errors.append("That vaccine is already recorded")
    return errors, vtype, name, given

ZIP_RANGES = {"short": 10, "medium": 25, "long": 50, "all": None}
DEFAULT_RANGE = "medium"

def get_zip_range(choice):
    key = (choice or "").lower()
    return ZIP_RANGES[key] if key in ZIP_RANGES else ZIP_RANGES[DEFAULT_RANGE]

@app.template_filter("tel")
def tel_filter(phone):
    return re.sub(r"[^\d+]","", phone or "")

def zip_to_number(zipcode):
    cleaned = re.sub(r"[\s-]","", zipcode or "")
    if not cleaned.isdigit():
        return None
    if len(cleaned) == 9:
        return int(cleaned[:5])
    if len(cleaned) in (4, 5):
        return int(cleaned)
    return None

def vet_image_path(vet):
    base = slugify(vet.clinic)
    for ext in ("jpg", "jpeg", "png", "webp"):
        rel = f"img/vets/{base}.{ext}"
        if os.path.isfile(os.path.join(app.static_folder, rel)):
            return rel
    return "img/vet-placeholder.svg"

@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))

@app.route("/")
def inicio():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))
    return render_template("index.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        user = User.query.filter_by(email=email).first()

        if user and user.check_password(password):
            login_user(user)
            next_page = request.args.get("next")
            if next_page and next_page.startswith("/") and not next_page.startswith("//"):
                return redirect(next_page)
            return redirect(url_for("dashboard"))

        flash("Password or email may be incorrect", "error")

    return render_template("login.html")

@app.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))
    form={}

    if request.method == "POST":
        campos = ("first_name", "last_name", "email", "phone", "zipcode")
        form = {c: request.form.get(c, "").strip() for c in campos}
        form["email"] = form["email"].lower()
        password = request.form.get("password", "")

        errors = []
        if not form["first_name"]:
            errors.append("Write your name.")
        if not form["last_name"]:
            errors.append("Write your last name.")
        if not EMAIL_RE.match(form["email"]):
            errors.append("The email has an incorrect format")
        elif User.query.filter_by(email=form["email"]).first():
            errors.append("There is an account with that email")
        if not PHONE_RE.match(form["phone"]):
            errors.append("The phone number is not valid")
        if not ZIP_RE.match(form["zipcode"]):
            errors.append("The zipcode is not valid")
        if len(password) < 8:
            errors.append("The password must have at leat 8 characters")

        if errors:
            for e in errors:
                flash(e, "error")
        else:
            user = User(**form)
            user.set_password(password)
            db.session.add(user)
            try:
                db.session.commit()
            except IntegrityError:
                db.session.rollback()
                flash("There is an account with that email", "error")
            else:
                login_user(user)
                return redirect(url_for("new_pet"))
    return render_template("newaccount.html", form=form)

GENDERS = ("male", "female")
LAST_OPTIONS = {"Mixed Breed", "Other"}

def get_breeds():
    result = {"dog": [], "cat": []}
    rows = sorted(Breed.query.all(),
                  key=lambda b: (b.name in LAST_OPTIONS, b.name.lower()))
    for b in rows:
        result[b.species].append({"id": b.id, "name": b.name})
    return result

@app.route("/pets/new", methods = ["GET", "POST"])
@login_required
def new_pet():
    breeds=get_breeds()
    form={}

    if request.method =="POST":
        camps = ("species", "breed_id", "name", "age", "gender", "birth_date")
        form = {c: request.form.get(c, "").strip() for c in camps}

        errors = []

        breed = None

        if form["species"] not in breeds:
            errors.append("Is your pet a dog or a cat?")
        else: 
            if form["breed_id"].isdigit():
                breed = db.session.get(Breed, int(form["breed_id"]))
            if breed is None or breed.species != form["species"]:
                errors.append("Choose a breed")
        if not 1 <= len(form["name"]) <= 50:
            errors.append("Write your pet's name (max 50 characters)")

        if not form["age"].isdigit() or not 0<= int(form["age"]) <= 40:
            errors.append("The age must be between 0 and 40 years")

        if form["gender"] not in GENDERS:
            errors.append("Choose the gender")

        birth=None
        try:
            birth = datetime.strptime(form["birth_date"], "%Y-%m-%d").date()
            if birth > date.today():
                errors.append("The date cannot be in the future")
        except ValueError:
            errors.append("The birth date is not valid")

        photo_img = None
        file = request.files.get("photo")
        if file and file.filename:
            try:
                photo_img = prepare_photo(file)
            except ValueError as err:
                errors.append(str(err))

        if errors:
            for e in errors:
                flash(e, "error")
        else:
            photo_name = store_photo(photo_img) if photo_img else None 
            pet = Pet(user_id= current_user.id, breed_id=breed.id, name=form["name"], age= int(form["age"]), gender=form["gender"], birth_date=birth, photo=photo_name)
            db.session.add(pet)
            try:
                db.session.commit()
            except Exception:
                db.session.rollback()
                remove_photo(photo_name)
                raise
            flash(f"{pet.name} has been added.", "Success")
            return redirect(url_for("dashboard", pet = pet.id))
    return render_template("new_pet.html", form=form, breeds=breeds, today=date.today().isoformat())

@app.route("/dashboard")
@login_required
def dashboard():
    pets = sorted(current_user.pets, key=lambda p: p.id)
    selected = None
    if pets:
        wanted = request.args.get("pet", type=int)
        selected = next((p for p in pets if p.id == wanted), pets[0])
    return render_template("dashboard.html", pets=pets, selected=selected)

def safe_next(target):
    if target and target.startswith("/") and not target.startswith(("//", "/\\")):
        return target
    return ""

ACCOUNT_FIELDS = ("first_name", "last_name", "phone", "zipcode")

@app.route("/account", methods=["GET", "POST"])
@login_required
def account():
    next_page = safe_next(request.args.get("next", ""))
    form = {f: getattr(current_user, f) for f in ACCOUNT_FIELDS}

    if request.method == "POST":
        form = {f: request.form.get(f, "").strip() for f in ACCOUNT_FIELDS}
        errors = []
        if not 1<= len(form["first_name"]) <= 50:
            errors.append("Write your name (max 50 characters)")
        if not 1<= len(form["last_name"]) <= 50:
            errors.append("Write your last name (max 50 characters)")
        if not PHONE_RE.match(form["phone"]):
            errors.append("The phone number is not valid")
        if not ZIP_RE.match(form["zipcode"]):
            errors.append("The zipcode is not valid")

        if errors:
            for e in errors:
                flash(e, "error")
        else:
            changed = [f for f in ACCOUNT_FIELDS if getattr(current_user, f) != form[f]]
            if not changed:
                flash("There was nothing to change", "warning")
            else:
                for f in changed:
                    setattr(current_user, f, form[f])
                db.session.commit()
                flash("Your account was updated", "success")
                if "zipcode" in changed and zip_to_number(form["zipcode"]) is None:
                    flash("Heads up: the veterinary search only works with numeric zipcode, so you will only see the full list", "warning")
                return redirect(next_page or url_for("dashboard"))
    return render_template("account.html", form=form, next_page=next_page)

@app.route("/account/zipcode")
@login_required
def chnage_zipcode():
    nxt = safe_next(request.args.get("next", ""))
    return redirect(url_for("account, next=nxt") if nxt else url_for("account"))

@app.route("/pets/<int:pet_id>/tracking", methods=["GET", "POST"])
@login_required
def tracking(pet_id):
    pet = get_own_pet_or_404(pet_id)
    form={}

    if request.method == "POST":
        form = {c: request.form.get(c,"").strip() for c in ("weight", "size", "track_date")}
        errors = []

        weight = parse_positive_float(form["weight"],150)
        if weight is None:
            errors.append("Weights must be a number between 0 and 150 kg.")

        size =parse_positive_float(form["size"], 150)
        if size is None:
            errors.append("Size must be a number between 0 and 150 cm.")

        track_date = None
        try:
            track_date = datetime.strptime(form["track_date"], "%Y-%m-%d").date()
            if track_date > date.today():
                errors.append("The date cannot be in the future.")
            elif track_date < pet.birth_date:
                errors.append("The date cannot be before your pet's birth.")
        except ValueError:
            errors.append("The date is not valid.")

        if errors: 
            for e in errors:
                flash(e, "error")
        else:
            db.session.add(Track(pet_id = pet.id, weight_kg = weight, size_cm = size, track_date = track_date))
            db.session.commit()
            flash("Track saved", "success")
            return redirect(url_for("tracking", pet_id=pet.id))
    history = (Track.query.filter_by(pet_id=pet.id).order_by(Track.track_date.desc(), Track.id.desc()).limit(10).all())
    rows = [(t, weight_status(pet, t.weight_kg, t.track_date)) for t in history]

    last = history[0] if history else None
    status = rows[0][1] if rows else None
    gauge = build_gauge(pet.breed, last.weight_kg) if last else None

    return render_template("tracking.html", pet= pet, form= form, last=last, status=status, gauge= gauge, rows = rows, status_text =STATUS_TEXT, today= date.today().isoformat())

@app.route("/pets/<int:pet_id>/diet")
@login_required
def diet(pet_id):
    pet = get_own_pet_or_404(pet_id)
    last= (Track.query.filter_by(pet_id=pet.id).order_by(Track.track_date.desc(),Track.id.desc()).first())

    status = None
    info = None
    items = []
    stale = False
    if last:
        status = weight_status(pet, last.weight_kg, last.track_date)
        key = "perfect" if status == "no_reference" else status
        meals = (Meal.query.filter_by(species=pet.breed.species, status=key).order_by(Meal.sort_order, Meal.id).all())
        stale = (date.today()-last.track_date).days >60
        info = build_feeding_info(pet, last, status)
        items = [{"meal": m, "plan": build_plan(m, info)} for m in meals]

    return render_template("diet.html", pet=pet, last=last, status=status, info=info, items=items, stale=stale, status_text=STATUS_TEXT, note= DIET_NOTES.get(status), currency=CURRENCY, prices_as_of = PRICES_AS_OF)

@app.route("/pets/<int:pet_id>/vaccines", methods=["GET", "POST"])
@login_required
def vaccines(pet_id):
    pet= get_own_pet_or_404(pet_id)
    age =check_age(pet)
    if age is None:
        flash("The birth date of the pet is not valid", "error")
        return redirect(url_for("dashboard", pet=pet.id))
    types = (VaccineType.query.filter_by(species=pet.breed.species).order_by(VaccineType.sort_order, VaccineType.id).all())
    vaccinations = (Vaccination.query.filter_by(pet_id=pet.id).order_by(Vaccination.given_date.desc(), Vaccination.id.desc()).all())
    rows = vaccine_schedule(pet,vaccinations)
    pending = [r for r in rows if r["status"] in ("start", "overdue")]
    view= "needed" if pending else "completed"
    form = {}
    if request.method == "POST":
        fields = ("vaccine", "other_name", "dose", "given_date")
        form = {f: request.form.get(f, "").strip() for f in fields}
        errors, vtype, name, given = validate_vaccine_form(pet, types, form)
        if errors:
            for e in errors:
                flash(e, "error")
            view = "form"
        else:
            db.session.add(Vaccination(pet_id=pet.id, vaccine_type_id = vtype.id if vtype else None, name=name, dose=form["dose"], given_date = given))
            db.session.commit()
            flash("Vaccine saved", "success")
            return redirect(url_for("vaccines", pet_id = pet.id))
    elif request.args.get("apply") == "1":
        view = "form"

    last = vaccinations[0] if vaccinations else None
    next_row = min(rows, key=lambda r: r["due"]) if (rows and not pending) else None

    return render_template("vaccines.html", pet=pet, age=age, view=view, form=form, types=types, pending=pending, last=last, next_row=next_row, history=vaccinations, status_text=VACC_STATUS_TEXT, today=date.today().isoformat())

@app.route("/pets/<int:pet_id>/veterinary")
@login_required
def veterinary(pet_id):
    pet = get_own_pet_or_404(pet_id)
    choice = request.args.get("range", DEFAULT_RANGE).lower()
    if choice not in ZIP_RANGES:
        choice = DEFAULT_RANGE
    zip_range = get_zip_range(choice)       
    zipcode = current_user.zipcode
    center = zip_to_number(zipcode)
    vets = []
    error = None

    if choice == "all":
        order = ([func.abs(Vet.zip_num - center), Vet.name]
                 if center is not None else [Vet.name])
        vets = Vet.query.order_by(*order).all()
        if not vets:
            error = "There are no veterinaries registered yet."

    elif center is None:
        error = (f"Your zipcode ({zipcode}) is not in a format we can search. "
                 "It should have 5 digits.")

    else:
        vets = (Vet.query
                .filter(Vet.zip_num.between(center - zip_range, center + zip_range))
                .order_by(func.abs(Vet.zip_num - center), Vet.name)
                .all())

        if not vets:
            error = (f"There are no veterinaries registered within ±{zip_range} "
                     f"of your zipcode ({zipcode}).")

    return render_template("veterinary.html", pet=pet, zipcode=zipcode, center=center,
                           vets=vets, error=error, zip_range=zip_range,
                           choice=choice, ranges=ZIP_RANGES)

@app.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("inicio"))

if __name__ == "__main__":
    with app.app_context():
        db.create_all()      
    app.run(debug=True)