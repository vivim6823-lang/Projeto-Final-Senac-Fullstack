import unittest

from app import create_app


class CinemaxApiTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app(
            {
                "TESTING": True,
                "CORS_ORIGINS": ["http://localhost:5173"],
            }
        )
        self.client = self.app.test_client()

    def register(self, email="ana@example.com", name="Ana Silva"):
        response = self.client.post(
            "/api/auth/register",
            json={"name": name, "email": email, "password": "senha123"},
        )
        self.assertEqual(response.status_code, 201, response.get_json())
        data = response.get_json()
        return data["access_token"], data["user"]

    @staticmethod
    def headers(token):
        return {"Authorization": f"Bearer {token}"}

    def get_session(self):
        sessions = self.client.get(
            "/api/sessions?movie_id=duna-parte-dois"
        ).get_json()
        self.assertTrue(sessions)
        return sessions[0]

    def test_health_and_react_movie_payload(self):
        health = self.client.get("/api/health").get_json()
        self.assertEqual(health, {"status": "ok", "storage": "memory"})
        response = self.client.get("/api/movies.json")
        movies = response.get_json()
        self.assertEqual(len(movies), 4)
        self.assertEqual(movies[0]["id"], "duna-parte-dois")
        self.assertEqual(movies[0]["title"], "Duna: Parte Dois")
        self.assertTrue(
            {
                "filterGenre",
                "genreLabel",
                "detailGenre",
                "duration",
                "rating",
                "poster",
                "description",
                "reviews",
            }.issubset(movies[0])
        )
        self.assertEqual(
            self.client.get("/api/movies/duna-parte-dois").status_code, 200
        )
        self.assertEqual(self.client.get("/api/movies/missing").status_code, 404)

    def test_register_login_profile_duplicate_and_logout(self):
        token, user = self.register()
        self.assertEqual(user["name"], "Ana Silva")
        self.assertEqual(
            self.client.get("/api/me", headers=self.headers(token)).get_json(),
            {"user": user},
        )
        self.assertEqual(
            self.client.post(
                "/api/auth/register",
                json={
                    "name": "Outra Pessoa",
                    "email": "ANA@example.com",
                    "password": "senha123",
                },
            ).status_code,
            409,
        )
        login = self.client.post(
            "/api/auth/login",
            json={"email": "ANA@example.com", "password": "senha123"},
        )
        self.assertEqual(login.status_code, 200)
        self.assertTrue(login.get_json()["access_token"])
        self.assertEqual(
            self.client.post(
                "/api/auth/login",
                json={"email": "ana@example.com", "password": "errada"},
            ).status_code,
            401,
        )
        self.assertEqual(
            self.client.post(
                "/api/auth/logout", headers=self.headers(token)
            ).status_code,
            200,
        )
        self.assertEqual(
            self.client.get("/api/me", headers=self.headers(token)).status_code,
            401,
        )

    def test_registration_validates_full_name_email_password_and_confirmation(self):
        invalid = [
            {"name": "Ana", "email": "ana@example.com", "password": "senha123"},
            {"name": "Ana Silva", "email": "email-invalido", "password": "senha123"},
            {"name": "Ana Silva", "email": "ana@example.com", "password": "123"},
            {
                "name": "Ana Silva",
                "email": "ana@example.com",
                "password": "senha123",
                "confirm_password": "outra",
            },
        ]
        for payload in invalid:
            with self.subTest(payload=payload):
                self.assertEqual(
                    self.client.post("/api/auth/register", json=payload).status_code,
                    400,
                )

    def test_cinemas_sessions_and_seat_map(self):
        cinemas = self.client.get("/api/cinemas").get_json()
        self.assertEqual(len(cinemas), 2)
        session = self.get_session()
        filtered = self.client.get(
            "/api/sessions"
            f"?movie_id={session['movie']['id']}"
            f"&cinema_id={session['cinema']['id']}"
            f"&date={session['date']}"
        ).get_json()
        self.assertTrue(filtered)
        self.assertTrue(
            all(item["cinema"]["id"] == session["cinema"]["id"] for item in filtered)
        )
        seat_map = self.client.get(
            f"/api/sessions/{session['id']}/seats"
        ).get_json()
        self.assertEqual(len(seat_map["seats"]), 64)
        self.assertEqual(seat_map["occupied_count"], 5)
        self.assertEqual(
            {seat["label"] for seat in seat_map["seats"] if seat["status"] == "occupied"},
            {"A3", "B6", "C2", "D7", "F4"},
        )
        self.assertEqual(
            self.client.get("/api/sessions?date=not-a-date").status_code, 400
        )

    def test_products_have_prices_and_frontend_product_ids(self):
        snacks = self.client.get("/api/snacks").get_json()
        by_id = {snack["id"]: snack for snack in snacks}
        self.assertEqual(by_id["pipoca"]["price"], 28)
        self.assertEqual(by_id["refri"]["price"], 16)
        self.assertTrue({"agua", "pipoca-pequena", "pipoca-media"}.issubset(by_id))

    def test_order_calculation_simulated_payment_and_history(self):
        token, _ = self.register()
        session = self.get_session()
        response = self.client.post(
            "/api/orders",
            headers=self.headers(token),
            json={
                "session_id": session["id"],
                "tickets": {"full": 1, "half": 1},
                "seats": ["A1", "B1"],
                "snacks": {"pipoca": 2, "refri": 1},
                "payment_method": "pix",
            },
        )
        self.assertEqual(response.status_code, 201, response.get_json())
        order = response.get_json()
        self.assertEqual(order["totals"]["tickets_cents"], 4800)
        self.assertEqual(order["totals"]["snacks_cents"], 7200)
        self.assertEqual(order["totals"]["total_cents"], 12000)
        self.assertFalse(order["payment"]["charged"])
        self.assertEqual(order["payment"]["status"], "approved")
        self.assertEqual(
            {ticket["seat"] for ticket in order["tickets"]}, {"A1", "B1"}
        )
        history = self.client.get(
            "/api/me/orders", headers=self.headers(token)
        ).get_json()
        self.assertEqual(len(history), 1)
        self.assertEqual(history[0]["order"]["reference"], order["order"]["reference"])
        self.assertEqual(
            self.client.get(
                f"/api/orders/{order['order']['id']}",
                headers=self.headers(token),
            ).get_json()["order"],
            order["order"],
        )

    def test_reserved_seat_is_rejected_and_seat_map_updates(self):
        token, _ = self.register()
        session = self.get_session()
        payload = {
            "session_id": session["id"],
            "tickets": {"full": 1},
            "seats": ["A1"],
            "snacks": {},
            "payment_method": "card",
        }
        self.assertEqual(
            self.client.post(
                "/api/orders", json=payload, headers=self.headers(token)
            ).status_code,
            201,
        )
        conflict = self.client.post(
            "/api/orders", json=payload, headers=self.headers(token)
        )
        self.assertEqual(conflict.status_code, 409)
        seats = self.client.get(
            f"/api/sessions/{session['id']}/seats"
        ).get_json()
        seat = next(item for item in seats["seats"] if item["label"] == "A1")
        self.assertEqual(seat["status"], "occupied")

    def test_temporary_reservation_can_be_used_once_in_an_order(self):
        token, _ = self.register()
        session = self.get_session()
        reservation = self.client.post(
            "/api/reservas",
            headers=self.headers(token),
            json={"session_id": session["id"], "seats": ["A1"]},
        )
        self.assertEqual(reservation.status_code, 201)
        reservation_data = reservation.get_json()

        seats = self.client.get(
            f"/api/sessoes/{session['id']}/assentos"
        ).get_json()
        self.assertEqual(
            next(seat for seat in seats["seats"] if seat["label"] == "A1")["status"],
            "reserved",
        )
        order = self.client.post(
            "/api/pedidos",
            headers=self.headers(token),
            json={
                "session_id": session["id"],
                "reservation_id": reservation_data["reservation_id"],
                "tickets": {"full": 1},
                "seats": ["A1"],
                "snacks": {},
                "payment_method": "pix",
            },
        )
        self.assertEqual(order.status_code, 201, order.get_json())
        self.assertEqual(
            next(
                seat
                for seat in self.client.get(
                    f"/api/sessoes/{session['id']}/assentos"
                ).get_json()["seats"]
                if seat["label"] == "A1"
            )["status"],
            "occupied",
        )
        self.assertEqual(
            len(
                self.client.get(
                    "/api/meus-pedidos", headers=self.headers(token)
                ).get_json()
            ),
            1,
        )

    def test_payment_endpoint_approves_or_refuses_without_charging(self):
        token, _ = self.register()
        approved = self.client.post(
            "/api/pagamentos",
            headers=self.headers(token),
            json={
                "method": "pix",
                "amount_cents": 3200,
                "simulation": "approved",
            },
        )
        self.assertEqual(approved.status_code, 200)
        self.assertEqual(approved.get_json()["status"], "approved")
        self.assertFalse(approved.get_json()["charged"])

        refused = self.client.post(
            "/api/pagamentos",
            headers=self.headers(token),
            json={
                "method": "card",
                "amount_cents": 3200,
                "simulation": "refused",
            },
        )
        self.assertEqual(refused.status_code, 200)
        self.assertEqual(refused.get_json()["status"], "refused")
        self.assertFalse(refused.get_json()["charged"])

    def test_refused_order_does_not_reserve_seats_or_create_history(self):
        token, _ = self.register()
        session = self.get_session()
        response = self.client.post(
            "/api/orders",
            headers=self.headers(token),
            json={
                "session_id": session["id"],
                "tickets": {"full": 1},
                "seats": ["A1"],
                "snacks": {},
                "payment_method": "pix",
                "payment_simulation": "refused",
            },
        )
        self.assertEqual(response.status_code, 402)
        self.assertEqual(
            self.client.get(
                "/api/meus-pedidos", headers=self.headers(token)
            ).get_json(),
            [],
        )
        seats = self.client.get(
            f"/api/sessoes/{session['id']}/assentos"
        ).get_json()
        self.assertEqual(
            next(seat for seat in seats["seats"] if seat["label"] == "A1")["status"],
            "available",
        )

    def test_movie_search_and_portuguese_routes(self):
        matches = self.client.get("/api/filmes?q=duna").get_json()
        self.assertEqual([movie["id"] for movie in matches], ["duna-parte-dois"])
        self.assertGreater(len(self.client.get("/api/produtos").get_json()), 0)
        session = self.get_session()
        self.assertEqual(
            self.client.get(f"/api/sessoes/{session['id']}").status_code,
            200,
        )

    def test_invalid_order_and_authentication_are_rejected(self):
        session = self.get_session()
        payload = {
            "session_id": session["id"],
            "tickets": {"full": 1},
            "seats": ["A1"],
            "snacks": {},
            "payment_method": "pix",
        }
        self.assertEqual(self.client.post("/api/orders", json=payload).status_code, 401)
        token, _ = self.register()
        cases = [
            {**payload, "seats": ["Z9"]},
            {**payload, "payment_method": "real-card"},
            {**payload, "tickets": {"full": 2}},
            {**payload, "snacks": {"unknown": 1}},
        ]
        for invalid_payload in cases:
            with self.subTest(payload=invalid_payload):
                self.assertEqual(
                    self.client.post(
                        "/api/orders",
                        json=invalid_payload,
                        headers=self.headers(token),
                    ).status_code,
                    400,
                )

    def test_orders_are_private_between_users(self):
        first_token, _ = self.register()
        session = self.get_session()
        response = self.client.post(
            "/api/orders",
            headers=self.headers(first_token),
            json={
                "session_id": session["id"],
                "tickets": {"full": 1},
                "seats": ["A1"],
                "snacks": {},
                "payment_method": "cash",
            },
        )
        order_id = response.get_json()["order"]["id"]
        second_token, _ = self.register("bia@example.com", "Bia Souza")
        self.assertEqual(
            self.client.get(
                f"/api/orders/{order_id}",
                headers=self.headers(second_token),
            ).status_code,
            404,
        )
        self.assertEqual(
            self.client.get(
                "/api/me/orders", headers=self.headers(second_token)
            ).get_json(),
            [],
        )

    def test_cors_is_configured_for_react_origin(self):
        response = self.client.get(
            "/api/movies.json",
            headers={"Origin": "http://localhost:5173"},
        )
        self.assertEqual(
            response.headers["Access-Control-Allow-Origin"],
            "http://localhost:5173",
        )
        denied = self.client.get(
            "/api/movies.json",
            headers={"Origin": "http://example.com"},
        )
        self.assertNotIn("Access-Control-Allow-Origin", denied.headers)


if __name__ == "__main__":
    unittest.main()
