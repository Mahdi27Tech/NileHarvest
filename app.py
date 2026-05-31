"""
NileHarvest UG — Uganda's Agricultural Platform
Features:
  ⭐ Product ratings & reviews
  📍 District-based market filtering
  📷 Image upload for products
  💬 Buyer-seller chat
  📊 Crop price trends
  🌦️ Weather API integration
"""

import os, uuid, json, time, random
from datetime import datetime, timedelta
from flask import (Flask, render_template, request, redirect, url_for,
                   session, flash, jsonify, send_from_directory)
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

try:
    import requests as http_requests
    HAS_REQUESTS = True
except ImportError:
    HAS_REQUESTS = False

# ── APP SETUP ─────────────────────────────────────────────────────────
app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'nileharvest-ug-2025-nile-secret')

UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), 'static', 'uploads')
ALLOWED_EXT   = {'png', 'jpg', 'jpeg', 'gif', 'webp'}
app.config['MAX_CONTENT_LENGTH'] = 10 * 1024 * 1024

WEATHER_KEY  = os.environ.get('WEATHER_KEY', '')
WEATHER_CITY = 'Kampala,UG'

DB_FILE = os.path.join(os.path.dirname(__file__), 'instance', 'db.json')

UGANDA_DISTRICTS = [
    "Kampala","Wakiso","Mukono","Jinja","Iganga","Mbale","Soroti","Lira",
    "Gulu","Arua","Mbarara","Masaka","Hoima","Fort Portal","Nakaseke",
    "Entebbe","Ntungamo","Kabale","Moroto","Adjumani","Apac","Bugiri",
    "Bundibugyo","Bushenyi","Busia","Dokolo","Gomba","Ibanda","Isingiro",
    "Kaabong","Kabarole","Kaliro","Kamwenge","Kanungu","Kayunga","Kiboga",
    "Kiruhura","Kisoro","Kitgum","Koboko","Kotido","Kumi","Kyenjojo",
    "Luuka","Lwengo","Lyantonde","Manafwa","Maracha","Masindi","Mayuge",
    "Mityana","Moyo","Mpigi","Mubende","Nakapiripirit","Namayingo",
    "Nwoya","Otuke","Oyam","Pader","Pallisa","Rakai","Rukungiri",
    "Sembabule","Sheema","Sironko","Tororo","Yumbe","Zombo","Other"
]

CROP_EMOJIS = {
    "Maize":"🌽","Beans":"🫘","Coffee":"☕","Matoke":"🍌","Cassava":"🥔",
    "Tomatoes":"🍅","Groundnuts":"🥜","Rice":"🍚","Sorghum":"🌾",
    "Millet":"🌾","Sweet Potato":"🍠","Irish Potato":"🥔","Onions":"🧅",
    "Cabbages":"🥬","Eggplant":"🍆","Passion Fruit":"🍈","Pineapple":"🍍",
    "Watermelon":"🍉","Avocado":"🥑","Honey":"🍯","Pigs":"🐖",
    "Goats":"🐐","Chicken":"🐓","Cattle":"🐄","Fish":"🐟","Eggs":"🥚",
    "Milk":"🥛","Other":"🌾"
}

# ── DATABASE ──────────────────────────────────────────────────────────
def load_db():
    if not os.path.exists(DB_FILE):
        return dict(users={},posts=[],messages={},listings=[],reviews={},price_history={})
    try:
        with open(DB_FILE) as f:
            return json.load(f)
    except Exception:
        return dict(users={},posts=[],messages={},listings=[],reviews={},price_history={})

def save_db(db):
    os.makedirs(os.path.dirname(DB_FILE), exist_ok=True)
    with open(DB_FILE,'w') as f:
        json.dump(db, f, indent=2, default=str)

def seed_db():
    db = load_db()
    if db.get('posts'):
        return db

    # price history 30 days
    crops = ["Maize","Beans","Coffee","Tomatoes","Matoke","Cassava","Groundnuts","Rice"]
    base  = {"Maize":850,"Beans":2100,"Coffee":12500,"Tomatoes":3400,
             "Matoke":1200,"Cassava":450,"Groundnuts":3800,"Rice":2600}
    history = {}
    for crop in crops:
        p = base[crop]; prices = []
        for i in range(30):
            p = max(100, p + random.randint(-int(p*0.04), int(p*0.05)))
            day = (datetime.now()-timedelta(days=29-i)).strftime('%Y-%m-%d')
            prices.append({'date':day,'price':p})
        history[crop] = prices
    db['price_history'] = history

    db['users'] = {
        'u_okello': {'id':'u_okello','username':'Okello Moses','email':'okello@demo.ug',
            'password':generate_password_hash('demo123'),'role':'Farmer',
            'district':'Kampala','avatar':None,'bio':'Maize and coffee farmer from Kampala. 5 years experience.',
            'joined':'2024-01-15','verified':False,'rating':4.7,'ratings_count':14},
        'u_nakato': {'id':'u_nakato','username':'Dr. Grace Nakato','email':'nakato@demo.ug',
            'password':generate_password_hash('demo123'),'role':'Veterinarian',
            'district':'Kampala','avatar':None,'bio':'Certified vet — cattle & livestock, 10 years experience.',
            'joined':'2024-02-01','verified':True,'rating':4.9,'ratings_count':28},
        'u_nalubega': {'id':'u_nalubega','username':'Nalubega Florence','email':'nalubega@demo.ug',
            'password':generate_password_hash('demo123'),'role':'Gardener',
            'district':'Mukono','avatar':None,'bio':'Urban gardener — tomatoes, kale and herbs in Mukono.',
            'joined':'2024-03-10','verified':False,'rating':4.5,'ratings_count':9},
        'u_ssema': {'id':'u_ssema','username':'Ssemakula James','email':'ssema@demo.ug',
            'password':generate_password_hash('demo123'),'role':'Farmer',
            'district':'Nakaseke','avatar':None,'bio':'Large-scale maize and coffee farmer, Nakaseke district.',
            'joined':'2024-01-20','verified':False,'rating':4.3,'ratings_count':6},
        'u_mugisha': {'id':'u_mugisha','username':'Mugisha Robert','email':'mugisha@demo.ug',
            'password':generate_password_hash('demo123'),'role':'Trader',
            'district':'Mbarara','avatar':None,'bio':'Farm produce trader — Mbarara and Kampala markets.',
            'joined':'2024-04-05','verified':False,'rating':4.0,'ratings_count':3},
    }

    db['posts'] = [
        {'id':str(uuid.uuid4()),'user_id':'u_nakato','username':'Dr. Grace Nakato',
         'role':'Veterinarian','verified':True,
         'content':'⚠️ ALERT: ECF (East Coast Fever) cases rising in Iganga & Jinja. Symptoms: high fever, swollen lymph nodes, difficulty breathing. Apply acaricides every 7 days and call a vet immediately! 🐄',
         'image':None,'tag':'Veterinary','likes':['u_okello','u_ssema','u_nalubega'],
         'comments':[{'user':'Ssemakula James','uid':'u_ssema','text':'Calling you now doctor — one of my bulls looks sluggish!','time':'2025-03-30 09:15'}],
         'created_at':'2025-03-30 08:00'},
        {'id':str(uuid.uuid4()),'user_id':'u_nalubega','username':'Nalubega Florence',
         'role':'Gardener','verified':False,
         'content':'🍅 Harvested 80kg of Cal-J tomatoes from my 0.2-acre Mukono greenhouse! Sold at UGX 3,400/kg — UGX 272,000 in one day! Urban farming is real 💪 Who wants seedlings?',
         'image':None,'tag':'Yields','likes':['u_okello','u_nakato'],
         'comments':[
             {'user':'Okello Moses','uid':'u_okello','text':'What fertilizer are you using?','time':'2025-03-29 14:30'},
             {'user':'Nalubega Florence','uid':'u_nalubega','text':'CAN + organic compost. No shortcuts!','time':'2025-03-29 15:00'}],
         'created_at':'2025-03-29 12:00'},
        {'id':str(uuid.uuid4()),'user_id':'u_ssema','username':'Ssemakula James',
         'role':'Farmer','verified':False,
         'content':'Help needed 🙏 Maize leaves turning yellow from bottom up — week ago. Applied DAP but no top-dressing yet. Nitrogen deficiency? Nakaseke, 2 dry weeks.',
         'image':None,'tag':'Advice','likes':['u_okello'],
         'comments':[{'user':'Dr. Grace Nakato','uid':'u_nakato','text':'Classic N-deficiency! Top-dress with CAN at 100kg/acre when soil is moist.','time':'2025-03-28 10:00'}],
         'created_at':'2025-03-28 09:00'},
        {'id':str(uuid.uuid4()),'user_id':'u_okello','username':'Okello Moses',
         'role':'Farmer','verified':False,
         'content':'☕ Record coffee harvest! 3.2 tonnes from 0.6ha — Arabica fetching UGX 12,500/kg at Kampala cooperative. Secrets: shade trees, January pruning, CBD fungicide. Happy to mentor! 🌿',
         'image':None,'tag':'Yields','likes':['u_nalubega','u_ssema','u_nakato','u_mugisha'],
         'comments':[],'created_at':'2025-03-27 16:00'},
    ]

    db['listings'] = [
        {'id':str(uuid.uuid4()),'user_id':'u_ssema','seller':'Ssemakula James','district':'Nakaseke',
         'crop':'Maize','emoji':'🌽','description':'Dry maize grain, well-dried, no aflatoxin. Ready for immediate pickup or delivery within 50km.',
         'qty':500,'unit':'kg','price':850,'image':None,'organic':False,'status':'available','created_at':'2025-03-28','views':34,'orders':2},
        {'id':str(uuid.uuid4()),'user_id':'u_nalubega','seller':'Nalubega Florence','district':'Mukono',
         'crop':'Tomatoes','emoji':'🍅','description':'Fresh greenhouse Cal-J tomatoes. Organic, no synthetic pesticides. Harvested daily.',
         'qty':80,'unit':'kg','price':3400,'image':None,'organic':True,'status':'available','created_at':'2025-03-29','views':61,'orders':5},
        {'id':str(uuid.uuid4()),'user_id':'u_okello','seller':'Okello Moses','district':'Kampala',
         'crop':'Coffee','emoji':'☕','description':'Premium Arabica, sun-dried, sorted grade A. Perfect for export or local roasters.',
         'qty':200,'unit':'kg','price':12500,'image':None,'organic':True,'status':'available','created_at':'2025-03-27','views':88,'orders':3},
        {'id':str(uuid.uuid4()),'user_id':'u_mugisha','seller':'Mugisha Robert','district':'Mbarara',
         'crop':'Matoke','emoji':'🍌','description':'Fresh green matoke bunches, 8-12 fingers per bunch. Picked to order.',
         'qty':40,'unit':'bunches','price':1200,'image':None,'organic':False,'status':'available','created_at':'2025-03-26','views':29,'orders':1},
        {'id':str(uuid.uuid4()),'user_id':'u_ssema','seller':'Ssemakula James','district':'Nakaseke',
         'crop':'Beans','emoji':'🫘','description':'K132 beans, well dried and sorted. High germination rate if using as seed.',
         'qty':300,'unit':'kg','price':2100,'image':None,'organic':False,'status':'available','created_at':'2025-03-25','views':41,'orders':4},
        {'id':str(uuid.uuid4()),'user_id':'u_nakato','seller':'Dr. Grace Nakato','district':'Kampala',
         'crop':'Honey','emoji':'🍯','description':'Raw forest honey from Mabira Forest beehives. Unprocessed, naturally crystallised.',
         'qty':30,'unit':'jars','price':18000,'image':None,'organic':True,'status':'available','created_at':'2025-03-24','views':19,'orders':0},
    ]

    l = db['listings']
    db['reviews'] = {
        l[0]['id']:[
            {'user':'Okello Moses','uid':'u_okello','rating':5,'comment':'Very clean maize, well dried. Fast delivery to Kampala!','date':'2025-03-20'},
            {'user':'Mugisha Robert','uid':'u_mugisha','rating':4,'comment':'Good quality. Slightly more moisture than expected but still fine.','date':'2025-03-22'},
        ],
        l[1]['id']:[
            {'user':'Ssemakula James','uid':'u_ssema','rating':5,'comment':'Best tomatoes in Mukono! Always fresh and firm.','date':'2025-03-25'},
            {'user':'Okello Moses','uid':'u_okello','rating':5,'comment':'Organic quality is genuine — no pesticide smell at all.','date':'2025-03-27'},
        ],
        l[2]['id']:[
            {'user':'Mugisha Robert','uid':'u_mugisha','rating':5,'comment':'Premium grade, our roastery clients loved it!','date':'2025-03-15'},
        ],
    }

    db['messages'] = {
        'u_nakato::u_okello':[
            {'from':'u_nakato','text':'Hello Moses, top-dress your maize with CAN 100kg/acre soon!','time':'2025-03-28 10:05'},
            {'from':'u_okello','text':'Thank you Doctor! Split into two applications?','time':'2025-03-28 10:20'},
            {'from':'u_nakato','text':'Yes — two doses 3 weeks apart for best uptake.','time':'2025-03-28 10:25'},
        ]
    }

    save_db(db)
    return db

# ── HELPERS ───────────────────────────────────────────────────────────
def allowed(fn):
    return '.' in fn and fn.rsplit('.',1)[1].lower() in ALLOWED_EXT

def save_file(file_obj, subfolder):
    if not file_obj or not file_obj.filename or not allowed(file_obj.filename):
        return None
    fname = secure_filename(f"{uuid.uuid4().hex}_{file_obj.filename}")
    dest  = os.path.join(UPLOAD_FOLDER, subfolder)
    os.makedirs(dest, exist_ok=True)
    file_obj.save(os.path.join(dest, fname))
    return f"{subfolder}/{fname}"

def current_user():
    uid = session.get('user_id')
    return load_db()['users'].get(uid) if uid else None

def chat_key(a, b):
    return '::'.join(sorted([a, b]))

def time_ago(dt_str):
    try:
        dt   = datetime.strptime(str(dt_str)[:16], '%Y-%m-%d %H:%M')
        diff = datetime.now() - dt
        secs = diff.total_seconds()
        if secs < 60:   return 'just now'
        if secs < 3600: return f"{int(secs//60)}m ago"
        if diff.days==0:return f"{int(secs//3600)}h ago"
        if diff.days==1:return 'yesterday'
        return f"{diff.days}d ago"
    except Exception:
        return str(dt_str)[:10]

def avg_rating(reviews_list):
    if not reviews_list: return 0
    return round(sum(r['rating'] for r in reviews_list)/len(reviews_list), 1)

def star_html(rating):
    full  = int(rating)
    half  = 1 if (rating-full) >= 0.5 else 0
    empty = 5-full-half
    return ('★'*full) + ('½' if half else '') + ('☆'*empty)

app.jinja_env.filters['time_ago']    = time_ago
app.jinja_env.filters['avg_rating']  = avg_rating
app.jinja_env.filters['star_html']   = star_html
app.jinja_env.globals['crop_emojis'] = CROP_EMOJIS
app.jinja_env.globals['districts']   = UGANDA_DISTRICTS

# ── WEATHER ───────────────────────────────────────────────────────────
_wcache = {'data':None,'ts':0}

def icon_emoji(icon):
    m={'01':'☀️','02':'🌤️','03':'⛅','04':'☁️','09':'🌧️',
       '10':'🌦️','11':'⛈️','13':'❄️','50':'🌫️'}
    return m.get(icon[:2],'🌤️')

def get_weather():
    now = time.time()
    if _wcache['data'] and now-_wcache['ts'] < 1800:
        return _wcache['data']
    if WEATHER_KEY and HAS_REQUESTS:
        try:
            base = "https://api.openweathermap.org/data/2.5"
            cur  = http_requests.get(f"{base}/weather?q={WEATHER_CITY}&appid={WEATHER_KEY}&units=metric",timeout=6).json()
            fc   = http_requests.get(f"{base}/forecast?q={WEATHER_CITY}&appid={WEATHER_KEY}&units=metric&cnt=40",timeout=6).json()
            days = {}
            for item in fc.get('list',[]):
                d = item['dt_txt'][:10]
                days.setdefault(d,{'temps':[],'icons':[],'desc':''})
                days[d]['temps'].append(item['main']['temp'])
                days[d]['icons'].append(item['weather'][0]['icon'])
                days[d]['desc'] = item['weather'][0]['description'].title()
            week=[]
            for d,v in sorted(days.items())[:7]:
                ico = v['icons'][len(v['icons'])//2]
                week.append({'date':d,'day':datetime.strptime(d,'%Y-%m-%d').strftime('%a').upper(),
                             'emoji':icon_emoji(ico),'high':round(max(v['temps'])),
                             'low':round(min(v['temps'])),'desc':v['desc']})
            data={'temp':round(cur['main']['temp']),'desc':cur['weather'][0]['description'].title(),
                  'emoji':icon_emoji(cur['weather'][0]['icon']),'humidity':cur['main']['humidity'],
                  'wind':round(cur['wind']['speed']*3.6),'week':week,'source':'live'}
            _wcache.update(data=data,ts=now)
            return data
        except Exception:
            pass
    # demo
    today = datetime.now()
    icons = ['🌤️','⛅','🌧️','☀️','🌦️','⛅','☀️']
    descs = ['Partly Cloudy','Overcast','Rainy','Sunny','Light Rain','Cloudy','Sunny']
    week  = [{'date':(today+timedelta(days=i)).strftime('%Y-%m-%d'),
              'day':'TODAY' if i==0 else (today+timedelta(days=i)).strftime('%a').upper(),
              'emoji':icons[i],'high':random.randint(24,30),
              'low':random.randint(16,20),'desc':descs[i]} for i in range(7)]
    return {'temp':26,'desc':'Partly Cloudy','emoji':'🌤️','humidity':78,'wind':12,'week':week,'source':'demo'}

# ── ROUTES ────────────────────────────────────────────────────────────
@app.route('/login', methods=['GET','POST'])
def login():
    if request.method=='POST':
        db=load_db(); email=request.form.get('email','').strip().lower(); pw=request.form.get('password','')
        user=next((u for u in db['users'].values() if u['email'].lower()==email),None)
        if user and check_password_hash(user['password'],pw):
            session['user_id']=user['id']; flash(f"Welcome back, {user['username'].split()[0]}! 🌾",'success')
            return redirect(request.args.get('next') or url_for('index'))
        flash('Wrong email or password.','error')
    return render_template('login.html',user=None)

@app.route('/register',methods=['GET','POST'])
def register():
    if request.method=='POST':
        db=load_db(); username=request.form.get('username','').strip()
        email=request.form.get('email','').strip().lower(); pw=request.form.get('password','')
        if any(u['email'].lower()==email for u in db['users'].values()):
            flash('Email already registered.','error'); return redirect(url_for('register'))
        uid='u_'+uuid.uuid4().hex[:8]
        db['users'][uid]={'id':uid,'username':username,'email':email,
            'password':generate_password_hash(pw),'role':request.form.get('role','Farmer'),
            'district':request.form.get('district','Kampala'),'avatar':None,'bio':'',
            'joined':datetime.now().strftime('%Y-%m-%d'),'verified':False,'rating':0.0,'ratings_count':0}
        save_db(db); session['user_id']=uid
        flash(f"Welcome to NileHarvest, {username.split()[0]}! 🌾",'success')
        return redirect(url_for('index'))
    return render_template('register.html',user=None)

@app.route('/guest')
def guest_login():
    session['user_id']='u_okello'; flash("Signed in as Okello Moses (demo) 👋",'success')
    return redirect(url_for('index'))

@app.route('/logout')
def logout():
    session.clear(); flash('See you soon! 🌱','info'); return redirect(url_for('index'))

@app.route('/')
def index():
    db=seed_db(); user=current_user()
    posts=sorted(db['posts'],key=lambda x:x['created_at'],reverse=True)[:4]
    return render_template("index.html", user=user, posts=posts, w=get_weather(),
                           total_users=len(db['users']),total_posts=len(db['posts']),
                           total_listings=len(db['listings']))

@app.route('/feed')
def feed():
    db=seed_db(); tag=request.args.get('tag','All')
    posts=sorted(db['posts'],key=lambda x:x['created_at'],reverse=True)
    if tag!='All': posts=[p for p in posts if p.get('tag')==tag]
    return render_template('feed.html',user=current_user(),posts=posts,active_tag=tag)

@app.route('/post/new',methods=['GET','POST'])
def new_post():
    user=current_user()
    if request.method=='POST':
        db=load_db(); content=request.form.get('content','').strip()
        tag=request.form.get('tag','General')
        imgpath=save_file(request.files.get('image'),'posts')
        poster=user or {'id':'anon','username':request.form.get('name','Anonymous'),'role':'Visitor','verified':False}
        db['posts'].insert(0,{'id':str(uuid.uuid4()),'user_id':poster['id'],
            'username':poster['username'],'role':poster['role'],'verified':poster.get('verified',False),
            'content':content,'image':imgpath,'tag':tag,'likes':[],'comments':[],
            'created_at':datetime.now().strftime('%Y-%m-%d %H:%M')})
        save_db(db); flash('Posted! 🌾','success'); return redirect(url_for('feed'))
    return render_template('new_post.html',user=user)

@app.route('/post/<pid>/like',methods=['POST'])
def like_post(pid):
    db=load_db(); uid=(current_user() or {}).get('id',request.remote_addr)
    for p in db['posts']:
        if p['id']==pid:
            if uid in p['likes']: p['likes'].remove(uid); liked=False
            else: p['likes'].append(uid); liked=True
            save_db(db); return jsonify(liked=liked,count=len(p['likes']))
    return jsonify(error='not found'),404

@app.route('/post/<pid>/comment',methods=['POST'])
def comment_post(pid):
    db=load_db(); user=current_user()
    name=user['username'] if user else request.form.get('name','Anonymous')
    uid=user['id'] if user else 'anon'; text=request.form.get('text','').strip()
    if text:
        for p in db['posts']:
            if p['id']==pid:
                p['comments'].append({'user':name,'uid':uid,'text':text,'time':datetime.now().strftime('%Y-%m-%d %H:%M')})
                save_db(db); break
    return redirect(url_for('feed')+'#post-'+pid)

@app.route('/market')
def market():
    db=seed_db(); district=request.args.get('district','All'); crop=request.args.get('crop','All')
    organic=request.args.get('organic',''); sort_by=request.args.get('sort','newest')
    listings=[l for l in db['listings'] if l['status']=='available']
    if district!='All': listings=[l for l in listings if l['district']==district]
    if crop!='All':     listings=[l for l in listings if l['crop']==crop]
    if organic=='1':    listings=[l for l in listings if l.get('organic')]
    if sort_by=='price_asc':  listings.sort(key=lambda x:x['price'])
    elif sort_by=='price_desc':listings.sort(key=lambda x:x['price'],reverse=True)
    elif sort_by=='rating':   listings.sort(key=lambda x:avg_rating(db['reviews'].get(x['id'],[])),reverse=True)
    else: listings.sort(key=lambda x:x['created_at'],reverse=True)
    for l in listings:
        revs=db['reviews'].get(l['id'],[]); l['avg_rating']=avg_rating(revs); l['reviews_count']=len(revs)
    all_crops=sorted(set(l['crop'] for l in db['listings']))
    return render_template('market.html',user=current_user(),listings=listings,
                           all_crops=all_crops,sel_district=district,sel_crop=crop,
                           sel_organic=organic,sort_by=sort_by,reviews=db['reviews'])

@app.route('/market/listing/<lid>')
def listing_detail(lid):
    db=seed_db(); listing=next((l for l in db['listings'] if l['id']==lid),None)
    if not listing: flash('Not found.','error'); return redirect(url_for('market'))
    listing['views']=listing.get('views',0)+1; save_db(db)
    revs=db['reviews'].get(lid,[]); seller=db['users'].get(listing['user_id'],{})
    return render_template('listing_detail.html',user=current_user(),listing=listing,
                           reviews=revs,avg_rating=avg_rating(revs),seller=seller)

@app.route('/market/listing/<lid>/review',methods=['POST'])
def add_review(lid):
    db=load_db(); user=current_user()
    rating=int(request.form.get('rating',5)); comment=request.form.get('comment','').strip()
    name=user['username'] if user else request.form.get('name','Anonymous')
    uid=user['id'] if user else 'anon'
    if lid not in db['reviews']: db['reviews'][lid]=[]
    if any(r['uid']==uid for r in db['reviews'][lid]):
        flash('You already reviewed this listing.','error'); return redirect(url_for('listing_detail',lid=lid))
    db['reviews'][lid].append({'user':name,'uid':uid,'rating':rating,'comment':comment,'date':datetime.now().strftime('%Y-%m-%d')})
    save_db(db); flash('Review submitted! ⭐','success'); return redirect(url_for('listing_detail',lid=lid))

@app.route('/market/list',methods=['GET','POST'])
def list_produce():
    user=current_user()
    if request.method=='POST':
        db=load_db(); crop=request.form.get('crop','').strip()
        poster=user or {'id':'anon','username':request.form.get('seller_name','Anonymous'),
                        'district':request.form.get('district','Uganda')}
        imgpath=save_file(request.files.get('image'),'products')
        db['listings'].insert(0,{'id':str(uuid.uuid4()),'user_id':poster['id'],
            'seller':poster['username'],'district':poster.get('district',request.form.get('district','Uganda')),
            'crop':crop,'emoji':CROP_EMOJIS.get(crop,'🌾'),
            'description':request.form.get('description','').strip(),
            'qty':int(request.form.get('qty',0)),'unit':request.form.get('unit','kg'),
            'price':int(request.form.get('price',0)),'image':imgpath,
            'organic':'organic' in request.form,'status':'available',
            'created_at':datetime.now().strftime('%Y-%m-%d'),'views':0,'orders':0})
        save_db(db); flash('Produce listed! 🏪','success'); return redirect(url_for('market'))
    return render_template('list_produce.html',user=user)

@app.route('/prices')
def prices():
    db=seed_db(); crop=request.args.get('crop','Maize')
    history=db.get('price_history',{})
    if crop not in history: crop='Maize'
    latest={c:h[-1]['price'] for c,h in history.items() if h}
    changes={}
    for c,h in history.items():
        if len(h)>=2:
            pct=((h[-1]['price']-h[-2]['price'])/h[-2]['price'])*100
            changes[c]=round(pct,1)
    return render_template('prices.html',user=current_user(),crop=crop,
                           crops=list(history.keys()),history=history.get(crop,[]),
                           latest=latest,changes=changes,all_history=history)

@app.route('/weather')
def weather():
    return render_template('weather.html',user=current_user(),w=get_weather())

@app.route('/api/weather')
def api_weather():
    return jsonify(get_weather())

@app.route('/chat')
def chat():
    db=seed_db(); user=current_user()
    all_users=[u for u in db['users'].values() if not user or u['id']!=user.get('id')]
    convos=[]
    if user:
        for key,msgs in db['messages'].items():
            if user['id'] in key.split('::') and msgs:
                oid=[p for p in key.split('::') if p!=user['id']][0]
                other=db['users'].get(oid)
                if other: convos.append({'user':other,'last':msgs[-1]['text'][:48],'time':msgs[-1]['time'],'key':key})
    return render_template('chat.html',user=user,convos=convos,all_users=all_users,other=None,messages=[])

@app.route('/chat/<other_id>',methods=['GET','POST'])
def chat_with(other_id):
    db=seed_db(); user=current_user(); other=db['users'].get(other_id)
    if not other: flash('User not found.','error'); return redirect(url_for('chat'))
    uid=user['id'] if user else 'anon'; key=chat_key(uid,other_id)
    if request.method=='POST':
        text=request.form.get('text','').strip()
        if text:
            db['messages'].setdefault(key,[]).append({'from':uid,'text':text,'time':datetime.now().strftime('%Y-%m-%d %H:%M')})
            save_db(db)
        return redirect(url_for('chat_with',other_id=other_id))
    messages=db['messages'].get(key,[])
    all_users=[u for u in db['users'].values() if not user or u['id']!=user.get('id')]
    convos=[]
    if user:
        for k,msgs in db['messages'].items():
            if user['id'] in k.split('::') and msgs:
                oid=[p for p in k.split('::') if p!=user['id']][0]
                o2=db['users'].get(oid)
                if o2: convos.append({'user':o2,'last':msgs[-1]['text'][:48],'time':msgs[-1]['time'],'key':k})
    return render_template('chat.html',user=user,other=other,messages=messages,
                           all_users=all_users,convos=convos,active_key=key)

@app.route('/api/messages/<other_id>')
def api_messages(other_id):
    db=load_db(); user=current_user(); uid=user['id'] if user else 'anon'
    key=chat_key(uid,other_id); msgs=db['messages'].get(key,[])
    since=int(request.args.get('since',0))
    return jsonify(messages=msgs[since:],total=len(msgs))

@app.route('/vets')
def vets():
    db=seed_db()
    return render_template('vets.html',user=current_user(),
                           vets=[u for u in db['users'].values() if u['role']=='Veterinarian'])

AI_ANSWERS={
    'maize':"Yellow lower leaves = nitrogen deficiency. Top-dress with CAN at 100kg/acre when soil is moist. If yellowing has spots, apply Mancozeb fungicide for Northern Leaf Blight.",
    'bean':"Plant beans at Season A start (Mar–Apr) or Season B (Sep–Oct). Use K132 or NABE varieties. Apply DAP 50kg/acre at planting. Ensure good drainage.",
    'tomato':"Kampala tomato prices ~UGX 3,400/kg (up ~12% this week). List on NileHarvest Marketplace to sell directly to buyers with no middleman.",
    'coffee':"For Arabica: prune January, apply NPK 17:17:17 at 200g/tree, use CBD fungicide at berry formation. Shade trees improve quality significantly.",
    'armyworm':"Fall Armyworm: Apply Emamectin benzoate early morning. Use Bt spray biologically. Intercrop with beans. Act within 7 days of first sighting!",
    'newcastle':"Newcastle: twisted necks, green diarrhea, gasping. Vaccinate with Lasota day 1, day 21, every 3 months. Isolate sick birds, disinfect with Virkon-S.",
    'ecf':"East Coast Fever: fever, swollen lymph nodes, breathing difficulty. Apply acaricides every 7 days. Treat early with Buparvaquone — call a vet immediately!",
    'cassava':"Use CMD-resistant varieties (NASE 14). Rogue brown-streak infected plants. Always plant certified clean cuttings. Weed early.",
    'fertilizer':"For maize: DAP at planting (50kg/acre) + CAN top-dress at knee height (100kg/acre). Tomatoes: NPK 17:17:17 at transplanting, then CAN when fruiting.",
    'price':"Check the Price Trends page on NileHarvest for 30-day historical prices for all major Uganda crops — updated from Kampala Central Market.",
    'weather':"Kampala's long rains: March–May. Short rains: Oct–Dec. Plan planting around these seasons. Check the Weather page for your district forecast.",
}

@app.route('/advisor')
def advisor():
    return render_template('advisor.html',user=current_user())

@app.route('/advisor/ask',methods=['POST'])
def advisor_ask():
    q=(request.json or {}).get('question','').lower()
    reply="Great question! Post in the Community Feed where our verified vets and agronomists can give region-specific advice. Which district are you farming in?"
    for key,ans in AI_ANSWERS.items():
        if key in q: reply=ans; break
    return jsonify(reply=reply)

@app.route('/profile')
def profile():
    user=current_user()
    if not user: flash('Sign in to view your profile.','info'); return redirect(url_for('login',next='/profile'))
    db=load_db()
    return render_template('profile.html',user=user,
                           posts=[p for p in db['posts'] if p['user_id']==user['id']],
                           listings=[l for l in db['listings'] if l['user_id']==user['id']])

@app.route('/profile/edit',methods=['POST'])
def edit_profile():
    user=current_user()
    if not user: return redirect(url_for('login'))
    db=load_db()
    db['users'][user['id']]['bio']=request.form.get('bio','').strip()
    db['users'][user['id']]['district']=request.form.get('district','').strip()
    av=save_file(request.files.get('avatar'),'avatars')
    if av: db['users'][user['id']]['avatar']=av
    save_db(db); flash('Profile updated ✅','success'); return redirect(url_for('profile'))

@app.route('/uploads/<path:filename>')
def uploaded_file(filename):
    return send_from_directory(UPLOAD_FOLDER,filename)

if __name__=='__main__':
    seed_db()
    port=int(os.environ.get('PORT',5000))
    debug=os.environ.get('FLASK_ENV','development')=='development'
    print(f"\n🌾 NileHarvest → http://0.0.0.0:{port}")
    print(f"   Weather: {'LIVE ✅' if WEATHER_KEY else 'Demo mode (set WEATHER_KEY=your_key)'}")
    app.run(host='0.0.0.0',port=port,debug=debug)

# ── SUPPORT / TERMS / PRIVACY ─────────────────────────────────────────
@app.route('/support')
def support():
    return render_template('support.html', user=current_user())

@app.route('/terms')
def terms():
    return render_template('terms.html', user=current_user())

@app.route('/privacy')
def privacy():
    return render_template('privacy.html', user=current_user())
