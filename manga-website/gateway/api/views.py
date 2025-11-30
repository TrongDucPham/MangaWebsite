import requests
import logging
from django.http import JsonResponse
from django.conf import settings
from django.http import HttpResponse
from django.shortcuts import render, redirect
from django.views.decorators.csrf import csrf_exempt

# Base URLs for microservices
USERS_URL = "http://127.0.0.1:8001"
COMMENTS_URL = "http://127.0.0.1:8002"
NOTIFICATIONS_URL = "http://127.0.0.1:8003"
IMAGES_URL = "http://127.0.0.1:8004"


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def forward_request(request, base_url, path=""):
    url = f"{base_url}{path}"
    method = request.method

    # Build headers
    headers = {
        "Content-Type": request.META.get("CONTENT_TYPE", "application/json"),
    }
    # Forward Authorization header if present
    auth_header = request.META.get("HTTP_AUTHORIZATION")
    if auth_header:
        headers["Authorization"] = auth_header

    logger.info("➡️ Forwarding %s request to %s", method, url)
    logger.info("Headers: %s", headers)
    if request.body:
        logger.info("Body: %s", request.body.decode("utf-8"))

    try:
        resp = requests.request(
            method,
            url,
            data=request.body if method in ["POST", "PUT", "PATCH"] else None,
            params=request.GET,
            headers=headers,
        )

        logger.info("⬅️ Response %s from %s", resp.status_code, url)
        logger.info("Response headers: %s", resp.headers)
        if resp.content:
            logger.info("Response body: %s", resp.text[:500])  # log first 500 chars

        # Handle empty responses
        if resp.status_code == 204 or not resp.content.strip():
            return HttpResponse(status=resp.status_code)

        # Try to parse JSON safely
        try:
            return JsonResponse(resp.json(), safe=False, status=resp.status_code)
        except ValueError:
            return HttpResponse(
                resp.text,
                status=resp.status_code,
                content_type=resp.headers.get("Content-Type", "text/plain"),
            )

    except Exception as e:
        logger.error("❌ Error forwarding request: %s", str(e))
        return JsonResponse({"error": str(e)}, status=500)

@csrf_exempt
def users_proxy(request, path=""):
    if path.isdigit():
        return forward_request(request, USERS_URL, f"/users/{path}/")
    elif path:
        return forward_request(request, USERS_URL, f"/users/{path}/")
    else:
        return forward_request(request, USERS_URL, "/users/")


@csrf_exempt
def comments_proxy(request, path=""):
    if path.isdigit():
        url = f"{COMMENTS_URL}/comments/{path}/"
    else:
        url = f"{COMMENTS_URL}/comments/"
    return forward_request(request, url)

@csrf_exempt
def notifications_proxy(request, path=""):
    if path.isdigit():
        url = f"{NOTIFICATIONS_URL}/notifications/{path}/"
    else:
        url = f"{NOTIFICATIONS_URL}/notifications/"
    return forward_request(request, url)

@csrf_exempt
def images_proxy(request, path=""):
    if path.isdigit():
        url = f"{IMAGES_URL}/images/{path}/"
    elif path:
        url = f"{IMAGES_URL}/images/{path}/"   # title lookup
    else:
        url = f"{IMAGES_URL}/images/"
    return forward_request(request, url)

@csrf_exempt
def notifications_proxy(request, path=""):
    if path.isdigit():
        url = f"{NOTIFICATIONS_URL}/notifications/{path}/"
    else:
        url = f"{NOTIFICATIONS_URL}/notifications/" if not path else f"{NOTIFICATIONS_URL}/notifications/{path}/"
    return forward_request(request, url)


def home(request):
    # Fetch users from the Users microservice
    try:
        resp = requests.get(f"{USERS_URL}/users/")
        users = resp.json()
    except Exception:
        users = []

    return render(request, "home.html", {"users": users})

def register(request):
    if request.method == "POST":
        username = request.POST.get("username")
        email = request.POST.get("email")
        password = request.POST.get("password")

        if not username or not email or not password:
            return HttpResponse("All fields are required", status=400)

        resp = requests.post(f"{USERS_URL}/users/", json={"username": username, "email": email, "password": password})
        if resp.status_code in [200, 201]:
            # Optionally fetch new user and store id if your service returns it
            try:
                new_user_id = resp.json().get("id")
                request.session["user_id"] = new_user_id
                send_notification(new_user_id, "Registration successful", level="success")
            except Exception:
                pass
            return redirect("/")
        return HttpResponse(f"Error from microservice: {resp.text}", status=resp.status_code)
    return render(request, "register.html")


def user_profile(request):
    token = request.session.get("access_token")
    if not token:
        return redirect("/login/")

    resp = requests.get(
        "http://127.0.0.1:8001/users/me/",
        headers={"Authorization": f"Bearer {token}"}
    )
    if resp.status_code == 200:
        profile = resp.json()
        return render(request, "profile.html", {"profile": profile})
    else:
        return HttpResponse(f"Error: {resp.text}", status=resp.status_code)

def login_view(request):
    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")

        payload = {"username": username, "password": password}
        resp = requests.post(f"{USERS_URL}/api/token/", json=payload)  # use your actual token endpoint

        if resp.status_code == 200:
            tokens = resp.json()
            request.session["access_token"] = tokens["access"]
            request.session["refresh_token"] = tokens["refresh"]

            # Fetch profile and store user_id in session
            prof = requests.get(f"{USERS_URL}/users/me/",
                                headers={"Authorization": f"Bearer {tokens['access']}"})
            if prof.status_code == 200:
                user_id = prof.json().get("id")
                request.session["user_id"] = user_id
                send_notification(user_id, "Logged in successfully", level="success")

            return redirect("/manga/")
        else:
            return HttpResponse(f"Login failed: {resp.text}", status=resp.status_code)

    return render(request, "login.html")


def logout_view(request):
    user_id = request.session.get("user_id")
    request.session.flush()
    # We can’t access session after flush; send the notification first:
    send_notification(user_id, "Logged out", level="info")
    return redirect("/")


def manga_page(request):
    try:
        resp = requests.get(f"{IMAGES_URL}/images/")
        data = resp.json()
        # Handle both paginated dict and plain list
        if isinstance(data, dict) and "results" in data:
            mangas = data["results"]
        else:
            mangas = data
    except Exception:
        mangas = []
    return render(request, "manga.html", {"mangas": mangas})


def upload_manga(request):
    if request.method == "POST":
        title = request.POST.get("title")
        file = request.FILES.get("file")

        token = request.session.get("access_token")
        if not token:
            return HttpResponse("You must be logged in to upload manga", status=403)

        # Fetch user profile from Users microservice
        profile_resp = requests.get(
            f"{USERS_URL}/users/me/",
            headers={"Authorization": f"Bearer {token}"}
        )
        if profile_resp.status_code != 200:
            return HttpResponse("Could not fetch user profile", status=403)
        user_id = profile_resp.json().get("id")

        if not title or not file:
            return HttpResponse("Title and file are required", status=400)

        files = {"image": (file.name, file, file.content_type)}
        data = {"title": title, "user_id": user_id}

        try:
            resp = requests.post(
                f"{IMAGES_URL}/images/",
                data=data,
                files=files
            )
            if resp.status_code in [200, 201]:
                send_notification(user_id, f"Uploaded '{title}'", level="success")
                return redirect("/manga/")
            else:
                return HttpResponse(f"Error from microservice: {resp.text}", status=resp.status_code)
        except Exception as e:
            return HttpResponse(f"Gateway error: {str(e)}", status=500)

    return redirect("/manga/")



def delete_manga(request, manga_id):
    token = request.session.get("access_token")
    user_id = request.session.get("user_id")
    try:
        resp = requests.delete(f"{IMAGES_URL}/images/{manga_id}/",
                               headers={"Authorization": f"Bearer {token}"} if token else {})
        # Treat 200/204 as success
        if resp.status_code in [200, 204]:
            send_notification(user_id, f"Deleted manga #{manga_id}", level="warning")
        else:
            send_notification(user_id, f"Failed to delete manga #{manga_id}", level="error")
        return redirect("/manga/")
    except Exception as e:
        send_notification(user_id, f"Error deleting manga #{manga_id}", level="error")
        return HttpResponse(f"Error: {str(e)}", status=500)


def add_comment(request, manga_id):
    if request.method == "POST":
        token = request.session.get("access_token")
        if not token:
            return redirect("/login/")

        # Get logged-in user id from Users microservice
        profile_resp = requests.get(
            f"{USERS_URL}/users/me/",
            headers={"Authorization": f"Bearer {token}"}
        )
        if profile_resp.status_code != 200:
            return HttpResponse("Could not fetch user profile", status=403)
        user_id = profile_resp.json().get("id")

        text = request.POST.get("comment")
        payload = {"manga_id": manga_id, "text": text, "user_id": user_id}

        try:
            resp = requests.post(
                f"{COMMENTS_URL}/comments/",
                json=payload,
                headers={"Authorization": f"Bearer {token}"}
            )
            return redirect(f"/manga/{manga_id}/")
        except Exception as e:
            return HttpResponse(f"Error: {str(e)}", status=500)

def dashboard(request):
    token = request.session.get("access_token")
    if not token:
        return redirect("/login/")

    # Fetch manga list from Images microservice
    try:
        resp = requests.get(
            f"{IMAGES_URL}/images/",
            headers={"Authorization": f"Bearer {token}"}
        )
        mangas = resp.json()
    except Exception:
        mangas = []

    return render(request, "dashboard.html", {"mangas": mangas})

@csrf_exempt
def manga_detail(request, manga_id):
    token = request.session.get("access_token")
    if not token:
        return redirect("/login/")

    # Fetch manga info
    resp = requests.get(f"{IMAGES_URL}/images/{manga_id}/", headers={"Authorization": f"Bearer {token}"})
    if resp.status_code != 200:
        return HttpResponse("Manga not found", status=404)
    manga = resp.json()

    if request.method == "POST":
        text = request.POST.get("comment")
        if text:
            # Use session-stored user_id (fast), fallback to /users/me
            user_id = request.session.get("user_id")
            if not user_id:
                prof = requests.get(f"{USERS_URL}/users/me/", headers={"Authorization": f"Bearer {token}"})
                if prof.status_code == 200:
                    user_id = prof.json().get("id")
                    request.session["user_id"] = user_id

            payload = {"manga_id": manga_id, "text": text, "user_id": user_id}
            c_resp = requests.post(f"{COMMENTS_URL}/comments/", json=payload, headers={"Authorization": f"Bearer {token}"})
            if c_resp.status_code in [200, 201]:
                send_notification(user_id, "Comment posted", level="info")
            else:
                send_notification(user_id, "Failed to post comment", level="error")
        return redirect(f"/manga/{manga_id}/")

    # Fetch comments
    comments_resp = requests.get(f"{COMMENTS_URL}/comments/?manga_id={manga_id}", headers={"Authorization": f"Bearer {token}"})
    comments = comments_resp.json() if comments_resp.status_code == 200 else []
    return render(request, "manga_detail.html", {"manga": manga, "comments": comments})


def send_notification(user_id, message, level="info"):
    if not user_id:
        logger.warning("Skipping notification: missing user_id for message=%r", message)
        return
    payload = {"user_id": user_id, "message": message, "level": level}
    try:
        resp = requests.post(f"{NOTIFICATIONS_URL}/notifications/", json=payload)
        logger.info("Notification sent: %s %s", resp.status_code, payload)
    except Exception as e:
        logger.error("Failed to send notification: %s", e)