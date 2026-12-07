import unittest
from unittest.mock import patch

import app as dashboard


class FakeCursor:
    def __init__(self, connection):
        self.connection = connection
        self.rows = []
        self.row = None

    def execute(self, query, parameters=None):
        self.connection.executions.append((query, parameters))
        if query.startswith("SELECT * FROM users"):
            self.rows = self.connection.users
        elif query.startswith("SELECT * FROM posts"):
            self.rows = self.connection.posts
        elif query.startswith("SELECT COUNT(*) AS matching_count"):
            self.row = {"matching_count": len(self.connection.posts), "total_metric": 30}
        elif "AS metric_value FROM posts" in query:
            self.rows = [
                dict(self.connection.posts[0], metric_value=30)
            ] if self.connection.posts else []
        else:
            self.rows = []

    def fetchall(self):
        return self.rows

    def fetchone(self):
        return self.row

    def close(self):
        pass


class FakeConnection:
    def __init__(self):
        self.users = [{
            "user_id": 1,
            "full_name": "Ari User",
            "username": "ari",
            "created_at": None,
            "followers": 20,
        }]
        self.posts = [{
            "post_id": 1,
            "content": "Sample post",
            "created_at": None,
            "likes": 10,
            "comments": 15,
            "shares": 5,
        }]
        self.executions = []

    def cursor(self, dictionary=False):
        return FakeCursor(self)

    def commit(self):
        self.committed = True

    def rollback(self):
        pass

    def close(self):
        pass


class DashboardRoutesTest(unittest.TestCase):
    def setUp(self):
        dashboard.app.config.update(TESTING=True)
        self.connections = []

        def make_connection():
            connection = FakeConnection()
            self.connections.append(connection)
            return connection

        self.connection_patch = patch.object(dashboard, "get_connection", side_effect=make_connection)
        self.connection_patch.start()
        self.client = dashboard.app.test_client()

    def tearDown(self):
        self.connection_patch.stop()

    def test_dashboard_renders_interactive_forms_and_existing_data(self):
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Add social data", response.data)
        self.assertIn(b"Analyze posts", response.data)
        self.assertIn(b"Sample post", response.data)

    def test_add_post_binds_untrusted_post_text_as_a_parameter(self):
        content = "Promo'); DROP TABLE users; --"
        response = self.client.post("/posts", data={
            "content": content,
            "created_at": "2026-12-01T10:30",
            "likes": "4",
            "comments": "2",
            "shares": "1",
        })

        self.assertEqual(response.status_code, 302)
        query, parameters = self.connections[0].executions[0]
        self.assertIn("VALUES (%s, %s, %s, %s, %s)", query)
        self.assertNotIn(content, query)
        self.assertEqual(parameters[0], content)

    def test_add_user_binds_untrusted_username_as_a_parameter(self):
        username = "ari'); DROP TABLE posts; --"
        response = self.client.post("/users", data={
            "full_name": "Ari User",
            "username": username,
            "created_at": "2026-12-01T10:30",
            "followers": "20",
        })

        self.assertEqual(response.status_code, 302)
        query, parameters = self.connections[0].executions[0]
        self.assertIn("VALUES (%s, %s, %s, %s)", query)
        self.assertNotIn(username, query)
        self.assertEqual(parameters[1], username)

    def test_recorded_interaction_updates_post_count_in_same_transaction(self):
        response = self.client.post("/interactions", data={
            "user_id": "1",
            "post_id": "1",
            "type": "L",
            "created_at": "2026-12-01T10:30",
        })

        self.assertEqual(response.status_code, 302)
        executions = self.connections[0].executions
        self.assertIn("INSERT INTO interactions", executions[0][0])
        self.assertEqual(
            executions[1],
            ("UPDATE posts SET likes = likes + 1 WHERE post_id = %s", (1,)),
        )
        self.assertTrue(self.connections[0].committed)

    def test_invalid_post_preserves_input_and_does_not_execute_insert(self):
        response = self.client.post("/posts", data={
            "content": "A draft",
            "created_at": "2026-12-01T10:30",
            "likes": "-1",
            "comments": "0",
            "shares": "0",
        })

        self.assertEqual(response.status_code, 400)
        self.assertIn(b"Likes must be between 0", response.data)
        self.assertIn(b"A draft", response.data)
        self.assertEqual(self.connections[0].executions, [
            ("SELECT * FROM users ORDER BY followers DESC", None),
            ("SELECT * FROM posts ORDER BY likes DESC", None),
        ])

    def test_analysis_uses_bound_filters_and_renders_results(self):
        response = self.client.get(
            "/analyze?start_date=2026-12-01&end_date=2026-12-02"
            "&metric=engagement&minimum=5&limit=3"
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Top result:", response.data)
        analysis_connection = self.connections[0]
        aggregate_query, aggregate_params = analysis_connection.executions[0]
        self.assertIn("created_at >= %s", aggregate_query)
        self.assertIn("created_at < %s", aggregate_query)
        self.assertIn("(likes + comments + shares) >= %s", aggregate_query)
        self.assertEqual(aggregate_params[-1], 5)
        result_query, result_params = analysis_connection.executions[1]
        self.assertIn("LIMIT %s", result_query)
        self.assertEqual(result_params[-1], 3)

    def test_analysis_rejects_untrusted_metric_instead_of_building_sql(self):
        response = self.client.get(
            "/analyze?metric=likes%3B+DROP+TABLE+users&limit=5"
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn(b"Choose a supported analysis metric", response.data)
        self.assertEqual(len(self.connections), 1)
        self.assertEqual(len(self.connections[0].executions), 2)

    def test_analysis_rejects_reversed_date_range(self):
        response = self.client.get(
            "/analyze?start_date=2026-12-03&end_date=2026-12-01"
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn(b"Start date must be on or before end date", response.data)

    def test_analysis_handles_no_matching_posts(self):
        connection = FakeConnection()
        connection.posts = []
        self.connections.append(connection)
        with patch.object(dashboard, "get_connection", return_value=connection):
            response = self.client.get("/analyze?metric=likes&minimum=100")

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"No posts match these criteria", response.data)
        self.assertIn(b"<strong>0</strong> matching posts", response.data)


if __name__ == "__main__":
    unittest.main()
