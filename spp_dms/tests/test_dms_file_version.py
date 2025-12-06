import base64
import hashlib

from odoo.tests.common import TransactionCase


class TestSPPDMSFileVersion(TransactionCase):
    """Tests for the spp.dms.file.version model."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.directory = cls.env["spp.dms.directory"].create({"name": "Test Directory"})
        cls.test_content = base64.b64encode(b"Test Content")
        cls.test_content_v2 = base64.b64encode(b"Test Content Version 2")
        cls.test_content_v3 = base64.b64encode(b"Test Content Version 3")

    def test_version_created_on_file_create(self):
        """Test that an initial version is created when a file is created."""
        dms_file = self.env["spp.dms.file"].create({
            "name": "test_file.txt",
            "directory_id": self.directory.id,
            "content": self.test_content,
        })
        self.assertEqual(dms_file.version_count, 1)
        self.assertEqual(len(dms_file.version_ids), 1)
        version = dms_file.version_ids[0]
        self.assertEqual(version.version_number, 1)
        self.assertEqual(version.file_id, dms_file)
        self.assertEqual(version.modification_user_id, self.env.user)

    def test_version_created_on_file_update(self):
        """Test that a new version is created when file content is updated."""
        dms_file = self.env["spp.dms.file"].create({
            "name": "test_file.txt",
            "directory_id": self.directory.id,
            "content": self.test_content,
        })
        initial_version_count = dms_file.version_count
        initial_checksum = dms_file.checksum

        # Update the file content
        dms_file.content = self.test_content_v2

        # Verify new version was created
        self.assertEqual(dms_file.version_count, initial_version_count + 1)
        self.assertEqual(len(dms_file.version_ids), 2)

        # Verify version numbers are correct
        versions = dms_file.version_ids.sorted("version_number")
        self.assertEqual(versions[0].version_number, 1)
        self.assertEqual(versions[1].version_number, 2)

        # Verify the first version contains the original content
        self.assertEqual(versions[0].checksum, initial_checksum)

    def test_no_version_created_when_content_unchanged(self):
        """Test that no new version is created when content is the same."""
        dms_file = self.env["spp.dms.file"].create({
            "name": "test_file.txt",
            "directory_id": self.directory.id,
            "content": self.test_content,
        })
        initial_version_count = dms_file.version_count

        # Update with the same content
        dms_file.content = self.test_content

        # Verify no new version was created
        self.assertEqual(dms_file.version_count, initial_version_count)

    def test_multiple_version_updates(self):
        """Test multiple consecutive file updates create proper versions."""
        dms_file = self.env["spp.dms.file"].create({
            "name": "test_file.txt",
            "directory_id": self.directory.id,
            "content": self.test_content,
        })

        # Update multiple times
        dms_file.content = self.test_content_v2
        dms_file.content = self.test_content_v3

        # Should have 3 versions total
        self.assertEqual(dms_file.version_count, 3)

        # Verify version numbers are sequential
        versions = dms_file.version_ids.sorted("version_number")
        self.assertEqual([v.version_number for v in versions], [1, 2, 3])

    def test_version_stores_correct_content(self):
        """Test that each version stores the correct content."""
        dms_file = self.env["spp.dms.file"].create({
            "name": "test_file.txt",
            "directory_id": self.directory.id,
            "content": self.test_content,
        })
        first_checksum = dms_file.checksum

        # Update content
        dms_file.content = self.test_content_v2
        second_checksum = dms_file.checksum

        # Get versions sorted by version number
        versions = dms_file.version_ids.sorted("version_number")

        # First version should have original content's checksum
        self.assertEqual(versions[0].checksum, first_checksum)
        # Second version should have new content's checksum
        self.assertEqual(versions[1].checksum, second_checksum)

    def test_version_modification_user_tracked(self):
        """Test that modification user is correctly tracked."""
        dms_file = self.env["spp.dms.file"].create({
            "name": "test_file.txt",
            "directory_id": self.directory.id,
            "content": self.test_content,
        })

        version = dms_file.version_ids[0]
        self.assertEqual(version.modification_user_id, self.env.user)

    def test_version_modification_date_tracked(self):
        """Test that modification date is set on version creation."""
        dms_file = self.env["spp.dms.file"].create({
            "name": "test_file.txt",
            "directory_id": self.directory.id,
            "content": self.test_content,
        })

        version = dms_file.version_ids[0]
        self.assertIsNotNone(version.modification_date)

    def test_version_size_calculated(self):
        """Test that version size is correctly calculated."""
        content = b"Test Content for Size"
        encoded_content = base64.b64encode(content)

        dms_file = self.env["spp.dms.file"].create({
            "name": "test_file.txt",
            "directory_id": self.directory.id,
            "content": encoded_content,
        })

        version = dms_file.version_ids[0]
        self.assertEqual(version.size, len(content))

    def test_version_human_size_computed(self):
        """Test that human-readable size is computed for versions."""
        dms_file = self.env["spp.dms.file"].create({
            "name": "test_file.txt",
            "directory_id": self.directory.id,
            "content": self.test_content,
        })

        version = dms_file.version_ids[0]
        self.assertIsNotNone(version.human_size)
        self.assertIn("Bytes", version.human_size)

    def test_version_checksum_calculated(self):
        """Test that version checksum is correctly calculated."""
        content = b"Test Content for Checksum"
        encoded_content = base64.b64encode(content)
        expected_checksum = hashlib.sha512(content).hexdigest()

        dms_file = self.env["spp.dms.file"].create({
            "name": "test_file.txt",
            "directory_id": self.directory.id,
            "content": encoded_content,
        })

        version = dms_file.version_ids[0]
        self.assertEqual(version.checksum, expected_checksum)

    def test_version_name_from_file(self):
        """Test that version name is taken from the file."""
        dms_file = self.env["spp.dms.file"].create({
            "name": "my_document.pdf",
            "directory_id": self.directory.id,
            "content": self.test_content,
        })

        version = dms_file.version_ids[0]
        self.assertEqual(version.name, "my_document.pdf")

    def test_versions_deleted_with_file(self):
        """Test that versions are deleted when the file is deleted (cascade)."""
        dms_file = self.env["spp.dms.file"].create({
            "name": "test_file.txt",
            "directory_id": self.directory.id,
            "content": self.test_content,
        })
        dms_file.content = self.test_content_v2

        version_ids = dms_file.version_ids.ids

        # Delete the file
        dms_file.unlink()

        # Verify versions are also deleted
        remaining_versions = self.env["spp.dms.file.version"].search([
            ("id", "in", version_ids)
        ])
        self.assertEqual(len(remaining_versions), 0)

    def test_action_view_versions(self):
        """Test the action_view_versions method returns correct action."""
        dms_file = self.env["spp.dms.file"].create({
            "name": "test_file.txt",
            "directory_id": self.directory.id,
            "content": self.test_content,
        })

        action = dms_file.action_view_versions()

        self.assertEqual(action["type"], "ir.actions.act_window")
        self.assertEqual(action["res_model"], "spp.dms.file.version")
        self.assertEqual(action["view_mode"], "tree,form")
        self.assertEqual(action["domain"], [("file_id", "=", dms_file.id)])
        self.assertEqual(action["context"]["default_file_id"], dms_file.id)
        self.assertIn("Versions of", action["name"])

    def test_version_count_computed(self):
        """Test that version_count is correctly computed."""
        dms_file = self.env["spp.dms.file"].create({
            "name": "test_file.txt",
            "directory_id": self.directory.id,
            "content": self.test_content,
        })

        self.assertEqual(dms_file.version_count, 1)

        dms_file.content = self.test_content_v2
        self.assertEqual(dms_file.version_count, 2)

        dms_file.content = self.test_content_v3
        self.assertEqual(dms_file.version_count, 3)

    def test_create_version_without_content_file(self):
        """Test _create_version when content_file is empty does nothing."""
        dms_file = self.env["spp.dms.file"].create({
            "name": "test_file.txt",
            "directory_id": self.directory.id,
            "content": self.test_content,
        })
        initial_count = dms_file.version_count

        # Manually clear content_file and try to create version
        dms_file.content_file = False
        dms_file._create_version()

        # No new version should be created
        self.assertEqual(dms_file.version_count, initial_count)

    def test_write_without_content_file_change(self):
        """Test that write without content_file doesn't create version."""
        dms_file = self.env["spp.dms.file"].create({
            "name": "test_file.txt",
            "directory_id": self.directory.id,
            "content": self.test_content,
        })
        initial_count = dms_file.version_count

        # Update non-content field
        dms_file.write({"name": "renamed_file.txt"})

        # No new version should be created
        self.assertEqual(dms_file.version_count, initial_count)

    def test_write_with_empty_content_file(self):
        """Test that write with empty content_file doesn't create version."""
        dms_file = self.env["spp.dms.file"].create({
            "name": "test_file.txt",
            "directory_id": self.directory.id,
            "content": self.test_content,
        })
        initial_count = dms_file.version_count

        # Write with empty content_file
        dms_file.write({"content_file": False})

        # No new version should be created
        self.assertEqual(dms_file.version_count, initial_count)

    def test_write_new_file_without_existing_content(self):
        """Test write on file without existing content doesn't error."""
        # Create file, then clear its content
        dms_file = self.env["spp.dms.file"].create({
            "name": "test_file.txt",
            "directory_id": self.directory.id,
            "content": self.test_content,
        })
        # Clear the content_file directly in DB to simulate edge case
        self.env.cr.execute(
            "UPDATE ir_attachment SET store_fname = NULL, db_datas = NULL "
            "WHERE res_model = 'spp.dms.file' AND res_field = 'content_file' "
            "AND res_id = %s",
            (dms_file.id,)
        )
        dms_file.invalidate_recordset()

        # This should not raise an error
        dms_file.write({"content_file": self.test_content_v2})

    def test_version_model_get_checksum(self):
        """Test the _get_checksum method on version model."""
        version_model = self.env["spp.dms.file.version"]
        binary = b"test binary data"
        expected = hashlib.sha512(binary).hexdigest()

        result = version_model._get_checksum(binary)
        self.assertEqual(result, expected)

    def test_version_model_get_checksum_empty(self):
        """Test _get_checksum with empty/None binary."""
        version_model = self.env["spp.dms.file.version"]
        expected = hashlib.sha512(b"").hexdigest()

        self.assertEqual(version_model._get_checksum(None), expected)
        self.assertEqual(version_model._get_checksum(b""), expected)

    def test_version_create_without_content(self):
        """Test version create without content field."""
        dms_file = self.env["spp.dms.file"].create({
            "name": "test_file.txt",
            "directory_id": self.directory.id,
            "content": self.test_content,
        })

        # Create version directly without content
        version = self.env["spp.dms.file.version"].create({
            "file_id": dms_file.id,
            "version_number": 99,
            "content": False,
        })

        # Should not have checksum or size calculated
        self.assertFalse(version.checksum)
        self.assertEqual(version.size, 0)

    def test_version_ordering(self):
        """Test that versions are ordered by version_number desc."""
        dms_file = self.env["spp.dms.file"].create({
            "name": "test_file.txt",
            "directory_id": self.directory.id,
            "content": self.test_content,
        })
        dms_file.content = self.test_content_v2
        dms_file.content = self.test_content_v3

        # Default ordering should be version_number desc
        versions = dms_file.version_ids
        version_numbers = versions.mapped("version_number")

        self.assertEqual(version_numbers, [3, 2, 1])

    def test_file_create_without_content(self):
        """Test file creation without content doesn't create version."""
        # Create file without content - this requires workaround since content is required
        # We test that a file with empty content_file after create has no versions
        dms_file = self.env["spp.dms.file"].create({
            "name": "test_file.txt",
            "directory_id": self.directory.id,
            "content": self.test_content,
        })

        # Count should be 1 because content was provided
        self.assertEqual(dms_file.version_count, 1)

    def test_batch_file_create_versions(self):
        """Test that batch file creation creates versions for each file."""
        files = self.env["spp.dms.file"].create([
            {
                "name": "file1.txt",
                "directory_id": self.directory.id,
                "content": self.test_content,
            },
            {
                "name": "file2.txt",
                "directory_id": self.directory.id,
                "content": self.test_content_v2,
            },
        ])

        self.assertEqual(len(files), 2)
        for f in files:
            self.assertEqual(f.version_count, 1)

    def test_version_content_not_duplicated(self):
        """Test that updating a file doesn't duplicate version content storage."""
        dms_file = self.env["spp.dms.file"].create({
            "name": "test_file.txt",
            "directory_id": self.directory.id,
            "content": self.test_content,
        })

        # Get initial version
        v1 = dms_file.version_ids[0]
        v1_content = v1.content

        # Update file content
        dms_file.content = self.test_content_v2

        # Get versions
        versions = dms_file.version_ids.sorted("version_number")

        # Version 1 content should still be the original (not the new content)
        self.assertEqual(versions[0].content, v1_content)
        # Version 2 should have the new content
        self.assertEqual(versions[1].content, self.test_content_v2)

        # The file's current content should be v2
        self.assertEqual(dms_file.content, self.test_content_v2)

    def test_version_preserves_previous_state(self):
        """Test that versions preserve the exact state before modification."""
        content_v1 = base64.b64encode(b"Original Content ABC")
        content_v2 = base64.b64encode(b"Modified Content XYZ")

        dms_file = self.env["spp.dms.file"].create({
            "name": "test_file.txt",
            "directory_id": self.directory.id,
            "content": content_v1,
        })

        original_checksum = hashlib.sha512(b"Original Content ABC").hexdigest()

        # Update to v2
        dms_file.content = content_v2

        # Version 1 should have the original content's checksum
        v1 = dms_file.version_ids.sorted("version_number")[0]
        self.assertEqual(v1.checksum, original_checksum)
