from flask import Flask, request, jsonify
from pymongo import MongoClient
import uuid
# add flask_cors
from flask_cors import CORS
import os
from textwrap import dedent
import requests

# Initialize Flask app

app = Flask(__name__)
CORS(app)  # Enable CORS for all routes

system_prompt = dedent("""
You are a helpful store front generator assistant. You have to generate a simple store front webpage for the given prompt & user inputs. (Combine all the user inputs and prompt to generate the store front webpage)
Maximum 5 products on store front webpage.
Each product should have a title, description, price, and image.
For each product image, give unique name based on product title and fetch from unsplash.
For each product add Buy Now button which will open pinelabs payment gateway.
Strictly return only HTML code.
""")

ollama_url = "https://8b2c063057181.notebooks.jarvislabs.net"
img_gen_url = "https://75fa843026481.notebooks.jarvislabs.net/"

# MongoDB connection
client = MongoClient("mongodb+srv://adarshsingh9479020444:6rU7xJj2M4bovFuU@cluster0.gf7kv0d.mongodb.net/?retryWrites=true&w=majority&appName=Cluster0")
db = client["storeai"]
chats_collection = db["chats"]
store_fronts_collection = db["store_fronts"]

@app.route("/")
def home():
    # chats_collection.insert_one({"message": "Welcome to StoreAI!"})
    return "Welcome to the StoreAI Flask App!"

@app.route("/create_chat", methods=["POST"])
def create_chat():
    data = request.get_json()
    prompt = data.get("prompt")
    message = [
        {
            "role": "system",
            "content": system_prompt
        },
        {
            "role": "user",
            "content": prompt
        }
    ]
    chat_id = str(uuid.uuid4())  # Generate a unique chat ID
    # create a folder in one above path with chat_id
    test_folder_path = os.path.join("../static/test/", chat_id)
    os.makedirs(test_folder_path, exist_ok=True)
    prod_folder_path = os.path.join("../static/prod/", chat_id)
    os.makedirs(prod_folder_path, exist_ok=True)
    # create index.html file in the test folder
    
    index_file_path = os.path.join(prod_folder_path, "index.html")
    with open(index_file_path, "w") as f:
        f.write("<html><body><h1>Prod Store Front</h1></body></html>")
        f.close()

    post_data = {
        "model": "devstral",
        "messages": message,
        "stream": False,
    }
    response = requests.post(url=ollama_url + "/api/chat", json=post_data)
    resp_data = response.json()
    obj_data = resp_data.get("message", {}).get("content", "")

    index_file_path = os.path.join(test_folder_path, "index.html")
    with open(index_file_path, "w") as f:
        f.write(obj_data.strip())
        f.close()
    # image issue
    # soup = BeautifulSoup(obj_data, 'html.parser')

    # # Replace all image srcs
    # for i, img in enumerate(soup.find_all('img'), start=1):
    #     img['src'] = f'new_image_{i}.jpg'  # You can set your own logic here

    # # Output modified HTML
    # print(soup.prettify())
    message.append({
        "role": "assistant",
        "content": obj_data
    })

    
    store_fronts_collection.insert_one({
        "chat_id": chat_id,
        "prompt": prompt,
        "test_live_url": f"http://test.localdev:5001?id={chat_id}",
        "prod_live_url": f"http://prod.localdev:5001?id={chat_id}",
        # "test_live_url": f"https://{chat_id}.test.pages.storeai.tusharrajgupta.in",
        # "prod_live_url": f"https://{chat_id}.prod.pages.storeai.tusharrajgupta.in",
    })


    chats_collection.insert_one({"chat_id": chat_id, "prompt": prompt, "messages": message})
    return {"chat_id": chat_id}, 201

# @app.route("/get_image", methods=["GET"])
# def get_image():
#     with open(WORKFLOW_PATH, "r") as f:
#         workflow = json.load(f)

#     payload = {"prompt": workflow}

#     # === Step 1: Upload the workflow to ComfyUI server ===
#     workflow["6"]["inputs"]["text"] = "red necklace with diamond"
#     response = requests.post(f"{COMFYUI_API}/prompt", json=payload)
#     if response.status_code != 200:
#         raise Exception("Failed to send workflow to ComfyUI:", response.text)

#     prompt_id = response.json()['prompt_id']
#     print("Prompt ID:", prompt_id)

#     # === Step 2: Poll for result ===
#     result = None
#     while True:
#         res = requests.get(f"{COMFYUI_API}/history/{prompt_id}")
#         if res.status_code == 200:
#             result = res.json()
#             if result.get(prompt_id):
#                 break
#         time.sleep(1)

#     # === Step 3: Extract the output ===
#     outputs = result[prompt_id]["outputs"]
#     for node_id, node_data in outputs.items():
#         images = node_data.get("images", [])
#         for img in images:
#             print(img)
#             img_name = img["filename"]
#             subfolder = img["subfolder"]
#             full_path = f"{COMFYUI_API}/view?filename={img_name}&subfolder={subfolder}"
#             print("Generated image:", full_path)


@app.route("/get_chat/<chat_id>", methods=["GET"])
def get_chat(chat_id):
    chat = chats_collection.find_one({"chat_id": chat_id})
    if chat:
        # Convert ObjectId to string for JSON serialization
        chat["_id"] = str(chat["_id"])
        return jsonify(chat), 200
    else:
        return {"error": "Chat not found"}, 404
    
@app.route("/chat/<chat_id>", methods=["PUT"])
def update_chat(chat_id):
    data = request.get_json()
    new_message = data.get("message")
    if not new_message:
        return {"error": "Message content is required"}, 400
    
    chat = chats_collection.find_one({"chat_id": chat_id})
    if not chat:
        return {"error": "Chat not found"}, 404
    
    user_message = {
        "role": "user",
        "content": new_message
    }
    chat["messages"].append(user_message)

    post_data = {
        "model": "devstral",
        "messages": chat["messages"],
        "stream": False,
    }
    response = requests.post(url=ollama_url + "/api/chat", json=post_data)
    resp_data = response.json()
    obj_data = resp_data.get("message", {}).get("content", "")
    chat["messages"].append({
        "role": "assistant",
        "content": obj_data
    })
    html_content = obj_data.strip()
    # Save the HTML content to the test folder
    test_folder_path = os.path.join("../static/test/", chat_id)
    index_file_path = os.path.join(test_folder_path, "index.html")
    with open(index_file_path, "w") as f:
        f.write(html_content)
        f.close()
    chats_collection.update_one({"chat_id": chat_id}, {"$set": {"messages": chat["messages"]}})

    updated_chat = chats_collection.find_one({"chat_id": chat_id})
    if updated_chat:
        updated_chat["_id"] = str(updated_chat["_id"])
        return jsonify(updated_chat), 200
    else:
        return {"error": "Chat not found"}, 404
    
@app.route("/deploy_store/<chat_id>", methods=["GET"])
def deploy_store_fronts(chat_id):
    store_front = store_fronts_collection.find_one({"chat_id": chat_id})

    #copy index.html from test folder to prod folder
    if store_front:
        test_folder_path = os.path.join("../static/test/", chat_id)
        prod_folder_path = os.path.join("../static/prod/", chat_id)
        test_index_file_path = os.path.join(test_folder_path, "index.html")
        prod_index_file_path = os.path.join(prod_folder_path, "index.html")
        
        if os.path.exists(test_index_file_path):
            with open(test_index_file_path, "r") as f:
                content = f.read()
                f.close()
            with open(prod_index_file_path, "w") as f1:
                f1.write(content)
                f1.close()
    if not store_front:
        return {"error": "Store front not found"}, 404
    return {
        "test_live_url": store_front["test_live_url"],
        "prod_live_url": store_front["prod_live_url"]
    }, 200

if __name__ == "__main__":
    app.run(host="0.0.0.0", debug=True)