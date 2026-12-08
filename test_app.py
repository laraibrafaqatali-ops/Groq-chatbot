import app as chatbot


def test_home_page():

    client = chatbot.app.test_client()

    response = client.get("/")

    assert response.status_code == 200


def test_chat_success(monkeypatch):

    client = chatbot.app.test_client()

    def fake_response(messages):
        return "AI is Artificial Intelligence."

    monkeypatch.setattr(
        chatbot,
        "generate_response",
        fake_response
    )

    response = client.post(
        "/chat",
        json={
            "messages": [
                {
                    "role": "user",
                    "content": "What is AI?"
                }
            ]
        }
    )

    assert response.status_code == 200

    assert response.json["response"] == (
        "AI is Artificial Intelligence."
    )


def test_empty_message():

    client = chatbot.app.test_client()

    response = client.post(
        "/chat",
        json={"messages": []}
    )

    assert response.status_code == 400


def test_invalid_message():

    client = chatbot.app.test_client()

    response = client.post(
        "/chat",
        json={
            "messages": [
                {
                    "role": "invalid",
                    "content": "Hello"
                }
            ]
        }
    )

    assert response.status_code == 400