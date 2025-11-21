from flask import Flask, request, render_template
import pandas as pd
import random
from flask_sqlalchemy import SQLAlchemy
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

app = Flask(__name__)

# Load CSV files
trending_products = pd.read_csv("models/trending_products.csv")
train_data = pd.read_csv("models/clean_data.csv")

# Database configuration
app.secret_key = "alskdjfwoeieiurlskdjfslkdjf"
app.config['SQLALCHEMY_DATABASE_URI'] = "mysql://root:@localhost/ecom"
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

# Define database models
class Signup(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(100), nullable=False)
    password = db.Column(db.String(100), nullable=False)

class Signin(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), nullable=False)
    password = db.Column(db.String(100), nullable=False)

# Helper: truncate product names
def truncate(text, length):
    return text[:length] + "..." if len(text) > length else text

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

def keyword_based_recommendations(train_data, keyword, top_n=10):
    keyword = keyword.lower().strip()
    
    # Make sure Tags column is string and no NaN
    train_data = train_data.copy()
    train_data['Tags'] = train_data['Tags'].fillna('').astype(str).str.lower()
    
    # TF-IDF vectorization
    tfidf = TfidfVectorizer(stop_words='english')
    tfidf_matrix = tfidf.fit_transform(train_data['Tags'])
    
    # Transform the keyword as a query vector
    query_vec = tfidf.transform([keyword])
    
    # Compute cosine similarity between keyword and all products
    cosine_sim = cosine_similarity(query_vec, tfidf_matrix).flatten()
    
    # Get top N product indices
    top_indices = cosine_sim.argsort()[::-1][:top_n]
    
    # Return top products with non-zero similarity
    recommended = train_data.iloc[top_indices].copy()
    recommended['similarity'] = cosine_sim[top_indices]
    recommended = recommended[recommended['similarity'] > 0]
    
    return recommended[['Name','ReviewCount','Brand','ImageURL','Rating']]

# Content-based recommendations function
def content_based_recommendations(train_data, item_name, top_n=10):
    if item_name not in train_data['Name'].values:
        return pd.DataFrame()
    tfidf = TfidfVectorizer(stop_words='english')
    tfidf_matrix = tfidf.fit_transform(train_data['Tags'])
    cosine_sim = cosine_similarity(tfidf_matrix, tfidf_matrix)
    idx = train_data[train_data['Name'] == item_name].index[0]
    sim_scores = list(enumerate(cosine_sim[idx]))
    sim_scores = sorted(sim_scores, key=lambda x: x[1], reverse=True)
    top_indices = [i[0] for i in sim_scores[1:top_n+1]]
    return train_data.iloc[top_indices][['Name','ReviewCount','Brand','ImageURL','Rating']]

# Random images and price list
random_image_urls = [f"static/img/img_{i}.png" for i in range(1,9)]
price_list = [40,50,60,70,100,122,106,50,30,50]

# Routes
@app.route("/")
@app.route("/index")
def index():
    random_images = [random.choice(random_image_urls) for _ in range(len(trending_products))]
    return render_template("index.html",
                           trending_products=trending_products.head(8),
                           truncate=truncate,
                           random_product_image_urls=random_images,
                           random_price=random.choice(price_list),
                           signup_message=None)

@app.route("/main")
def main():
    return render_template("main.html",
                           content_based_rec=pd.DataFrame(),
                           truncate=truncate,
                           random_price=None,
                           message=None)

@app.route("/signup", methods=["POST"])
def signup():
    username = request.form['username']
    email = request.form['email']
    password = request.form['password']
    new_user = Signup(username=username,email=email,password=password)
    db.session.add(new_user)
    db.session.commit()
    random_images = [random.choice(random_image_urls) for _ in range(len(trending_products))]
    return render_template("index.html",
                           trending_products=trending_products.head(8),
                           truncate=truncate,
                           random_product_image_urls=random_images,
                           random_price=random.choice(price_list),
                           signup_message="User signed up successfully!")

@app.route("/signin", methods=["POST"])
def signin():
    username = request.form['signinUsername']
    password = request.form['signinPassword']
    
    # Check user in DB
    user = Signin.query.filter_by(username=username, password=password).first()
    if user:
        # Redirect to home page after login
        random_images = [random.choice(random_image_urls) for _ in range(len(trending_products))]
        return render_template("home.html",  # <-- your page
                               trending_products=trending_products.head(8),
                               random_product_image_urls=random_images,
                               truncate=truncate,
                               random_price=random.choice(price_list),
                               signup_message=f"Welcome, {username}!")
    else:
        return "Invalid username or password"

@app.route("/recommendations", methods=["POST"])
def recommendations():
    keyword = request.form.get("prod")
    nbr = int(request.form.get("nbr"))
    
    content_based_rec = keyword_based_recommendations(train_data, keyword, top_n=nbr)
    
    random_images = [random.choice(random_image_urls) for _ in range(len(content_based_rec))]
    message = None
    if content_based_rec.empty:
        message = f"No recommendations found for keyword: {keyword}"
    
    return render_template("main.html",
                           content_based_rec=content_based_rec,
                           truncate=truncate,
                           random_product_image_urls=random_images,
                           random_price=random.choice(price_list),
                           message=message)




@app.route("/home")
def home():
    random_images = [random.choice(random_image_urls) for _ in range(len(trending_products))]
    return render_template("home.html",
                           trending_products=trending_products.head(8),
                           truncate=truncate,
                           random_product_image_urls=random_images,
                           random_price=random.choice(price_list),
                           signup_message=None)


@app.route("/about")
def about():
    return render_template("about.html")

@app.route("/contact")
def contact():
    return render_template("contact.html")


if __name__ == "__main__":
    app.run(debug=True)
