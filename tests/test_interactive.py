from typing import List
from unittest.mock import patch

from tests.helpers import PluginsTestCase
from tutor import hooks, interactive
from tutor.types import Config


class InteractiveLanguageCodeTests(PluginsTestCase):
    def language_choices(self) -> List[str]:
        captured: dict[str, List[str]] = {}

        def fake_ask(*_args: object, **_kwargs: object) -> None:
            pass

        def fake_ask_choice(
            _question: str,
            key: str,
            _config: Config,
            _defaults: Config,
            choices: List[str],
        ) -> None:
            captured[key] = choices

        with patch.object(interactive, "ask", fake_ask):
            with patch.object(interactive, "ask_choice", fake_ask_choice):
                interactive.ask_questions({}, run_for_prod=False)

        return captured["LANGUAGE_CODE"]

    def test_french_canadian_is_offered(self) -> None:
        self.assertIn("fr-ca", self.language_choices())

    def test_plugins_can_add_language_codes(self) -> None:
        hooks.Filters.OPENEDX_LANGUAGE_CODES.add_item("xx-yy")
        self.assertIn("xx-yy", self.language_choices())
