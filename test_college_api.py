import unittest
from unittest.mock import patch, MagicMock

import college_api


def mock_response(data, ok=True, status=200):
    resp = MagicMock()
    resp.ok = ok
    resp.status_code = status
    resp.content = b"{}"
    resp.json.return_value = data
    resp.text = str(data)
    return resp


class TestCollegeAPI(unittest.TestCase):

    @patch("college_api._session.request")
    def test_get_courses(self, mock_req):
        mock_req.return_value = mock_response({"courses": ["BTECH-CSE"]})
        self.assertIn("courses", college_api.get_courses())

    @patch("college_api._session.request")
    def test_login_success(self, mock_req):
        mock_req.return_value = mock_response({"token": "abc"})
        self.assertEqual(college_api.login("arjun", "pass")["token"], "abc")

    @patch("college_api._session.request")
    def test_login_failure_raises_error(self, mock_req):
        mock_req.return_value = mock_response({}, ok=False, status=401)
        with self.assertRaises(college_api.CollegeAPIError):
            college_api.login("wrong", "wrong")

    def test_login_empty_input(self):
        with self.assertRaises(ValueError):
            college_api.login("", "")

    @patch("college_api._session.request")
    def test_token_sent_in_header(self, mock_req):
        mock_req.return_value = mock_response({"name": "arjun"})
        college_api.get_profile("mytoken")
        headers = mock_req.call_args.kwargs["headers"]
        self.assertEqual(headers["Authorization"], "Bearer mytoken")

    @patch("college_api._session.request")
    def test_create_request_has_idempotency_key(self, mock_req):
        mock_req.return_value = mock_response({"id": 1})
        college_api.create_request("tok", {"reason": "fever"})
        headers = mock_req.call_args.kwargs["headers"]
        self.assertIn("Idempotency-Key", headers)


if __name__ == "__main__":
    unittest.main()