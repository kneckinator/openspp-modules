import base64
import hashlib

from odoo import api, fields, models
from odoo.tools import human_size


class SPPDMSFileVersion(models.Model):
    _name = "spp.dms.file.version"
    _description = "DMS File Version"
    _order = "version_number desc"

    file_id = fields.Many2one(
        comodel_name="spp.dms.file",
        string="File",
        required=True,
        ondelete="cascade",
        index="btree",
    )
    version_number = fields.Integer(
        string="Version",
        required=True,
        readonly=True,
        index="btree",
    )
    content = fields.Binary(
        string="Content",
        attachment=True,
        prefetch=False,
        required=True,
    )
    size = fields.Float(
        string="Size",
        readonly=True,
    )
    human_size = fields.Char(
        string="Human Size",
        compute="_compute_human_size",
        store=True,
        readonly=True,
    )
    checksum = fields.Char(
        string="Checksum/SHA512",
        readonly=True,
        index="btree",
    )
    modification_date = fields.Datetime(
        string="Modification Date",
        readonly=True,
        default=fields.Datetime.now,
        index="btree",
    )
    modification_user_id = fields.Many2one(
        comodel_name="res.users",
        string="Modified By",
        readonly=True,
        default=lambda self: self.env.user,
        index="btree",
    )
    name = fields.Char(
        string="Filename",
        related="file_id.name",
        readonly=True,
        store=True,
    )

    @api.depends("size")
    def _compute_human_size(self):
        for record in self:
            record.human_size = human_size(record.size)

    def _get_checksum(self, binary):
        return hashlib.sha512(binary or b"").hexdigest()

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if "content" in vals and vals["content"]:
                binary = base64.b64decode(vals["content"] or "")
                vals["checksum"] = self._get_checksum(binary)
                vals["size"] = len(binary) if binary else 0
        return super().create(vals_list)
