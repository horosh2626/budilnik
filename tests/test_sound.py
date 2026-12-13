import sys
import tempfile
import unittest
import wave
from pathlib import Path
from unittest.mock import MagicMock, patch

from budilnik import sound


class SoundFilesTest(unittest.TestCase):
    def test_preinstalled_sounds(self):
        sounds = sound.available_sounds((".wav",))
        self.assertEqual(list(sounds.values()), ["Сигнал", "Колокольчик", "Мелодия"])
        for name in sounds:
            with wave.open(str(sound.SOUNDS_FOLDER / name)) as file:
                self.assertGreater(file.getnframes() / file.getframerate(), 1)

    def test_own_files(self):
        with tempfile.TemporaryDirectory() as folder:
            for name in ("Моя песня.mp3", "gong.WAV", "readme.txt"):
                (Path(folder) / name).touch()
            both = sound.available_sounds((".wav", ".mp3"), Path(folder))
            self.assertEqual(sorted(both.values()), ["gong", "Моя песня"])
            self.assertEqual(list(sound.available_sounds((".wav",), Path(folder))), ["gong.WAV"])

    def test_missing_folder(self):
        self.assertEqual(sound.available_sounds((".wav",), Path("нет такой папки")), {})


class PlayerTest(unittest.TestCase):
    def test_pygame_repeats_file(self):
        pygame = MagicMock()
        pygame.error = RuntimeError
        with patch.dict(sys.modules, pygame=pygame):
            player = sound.create_player()
            self.assertIsInstance(player, sound.PygamePlayer)
            player.play(Path("bell.wav"))
            pygame.mixer.music.load.assert_called_once_with("bell.wav")
            pygame.mixer.music.play.assert_called_once_with(loops=-1)
            pygame.mixer.music.load.side_effect = RuntimeError("плохой файл")
            with self.assertRaises(OSError):
                player.play(Path("bell.wav"))

    def test_winsound_is_next(self):
        winsound = MagicMock(SND_FILENAME=1, SND_ASYNC=2, SND_LOOP=4)
        with patch.dict(sys.modules, pygame=None, winsound=winsound):
            player = sound.create_player()
            player.play(Path("bell.wav"))
            winsound.PlaySound.assert_called_once_with("bell.wav", 7)

    def test_bell_when_nothing_works(self):
        with patch.dict(sys.modules, pygame=None, winsound=None), patch(
            "shutil.which", return_value=None
        ):
            self.assertIsInstance(sound.create_player(), sound.BellPlayer)

    def test_command_is_restarted_and_stopped(self):
        with patch.object(sound.shutil, "which", return_value="/bin/afplay"), patch.object(
            sound.subprocess, "Popen"
        ) as popen:
            player = sound.CommandPlayer()
            player.play(Path("bell.wav"))
            popen.return_value.poll.return_value = None
            player.keep_playing()
            self.assertEqual(popen.call_count, 1)
            popen.return_value.poll.return_value = 0
            player.keep_playing()
            self.assertEqual(popen.call_count, 2)
            popen.return_value.poll.return_value = None
            player.stop()
            popen.return_value.terminate.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
