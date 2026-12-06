import unittest

from webmanager.workspace import Entry, Workspace


class WorkspaceTests(unittest.TestCase):
    def test_adding_same_tab_twice_keeps_other_profile_separate(self):
        workspace = Workspace()
        work = Entry(("tab", "work-session", 21), object(), "Gmail")
        personal = Entry(("tab", "personal-session", 21), object(), "Gmail")
        self.assertEqual(workspace.add(work), 0)
        self.assertEqual(workspace.add(personal), 1)
        self.assertEqual(workspace.add(work), 0)
        self.assertEqual(workspace.entries, [work, personal])

    def test_insert_reorder_and_remove(self):
        workspace = Workspace()
        first = Entry(("window", 1), object(), "YouTube")
        second = Entry(("window", 2), object(), "Messenger")
        workspace.add(first)
        workspace.add(second, 0)
        workspace.move(1, 0)
        self.assertEqual(workspace.remove(0), first)
        self.assertEqual(workspace.entries, [second])
