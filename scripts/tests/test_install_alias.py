"""Pinned reinstallation must retain local names when upstream directories differ."""
import contextlib
import io
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import workspace_skills as skills
import configure_workspace_skills as config


class AliasTests(unittest.TestCase):
    def test_ordinary_skills_from_same_source_are_downloaded_together(self):
        lock={'sources':[{'repo':'example/skills','ref':'a'*40,'skills':[{'path':'skills/a','directory':'a'},{'path':'skills/b','directory':'b'}]}]}
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);helper=root/'helper.py';helper.write_text('# stub')
            with patch.object(skills,'DEST',root/'dest'),patch.object(skills,'read_lock',return_value=lock),patch.object(skills.subprocess,'run') as run,patch.object(config,'apply'),contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(skills.install(helper),0)
            self.assertEqual(run.call_count,1)
            self.assertIn('skills/a',run.call_args.args[0])
            self.assertIn('skills/b',run.call_args.args[0])

    def test_installer_passes_locked_directory_as_name(self):
        lock={'sources':[{'repo':'example/skills','ref':'a'*40,'skills':[{'path':'skills/skill-creator','directory':'skill-benchmark'}]}]}
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);helper=root/'helper.py';helper.write_text('# stub')
            with patch.object(skills,'DEST',root/'dest'),patch.object(skills,'read_lock',return_value=lock),patch.object(skills.subprocess,'run') as run,patch.object(config,'apply'),contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(skills.install(helper),0)
            command=run.call_args.args[0]
            self.assertEqual(command[command.index('--name')+1],'skill-benchmark')
            self.assertEqual(command[command.index('--path')+1],'skills/skill-creator')


if __name__=='__main__':unittest.main()
