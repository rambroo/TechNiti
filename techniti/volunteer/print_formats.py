# Copyright (c) 2026, Rohan Rambhiya and contributors
# For license information, please see license.txt

"""Graduation certificate and letter of recommendation, printed from a Graduated volunteer."""

STYLE = """
<style>
.wcww-doc { font-family: Georgia, 'Times New Roman', serif; color: #1d2b36; padding: 30px 40px; }
.wcww-doc .logo { text-align: center; } .wcww-doc .logo img { width: 200px; }
.wcww-doc h1 { text-align: center; color: #0b3a5b; letter-spacing: 2px; font-size: 30px; margin: 18px 0 6px; }
.wcww-doc .sub { text-align: center; color: #5a6b77; font-size: 14px; }
.wcww-doc .name { text-align: center; font-size: 30px; color: #0b3a5b; margin: 26px 0 10px; border-bottom: 2px solid #c9e45c; display: inline-block; padding: 0 30px 4px; }
.wcww-doc .body { font-size: 15px; line-height: 1.8; text-align: justify; }
.wcww-doc .sign { margin-top: 60px; }
.wcww-doc .sign .line { border-top: 1px solid #1d2b36; width: 220px; padding-top: 4px; }
.wcww-doc .warn { color: #b3261e; text-align: center; font-family: sans-serif; }
</style>
"""

HEADER = """
{% set s = frappe.get_doc("Volunteer Settings") %}
{% set types = frappe.get_all("Volunteer Activity Log", filters={"volunteer": doc.name, "status": "Approved", "activity_type": ["is", "set"]}, pluck="activity_type", distinct=True) %}
{% if doc.status != "Graduated" %}<p class="warn">{{ _("Draft: {0} has not graduated yet.").format(doc.full_name) }}</p>{% endif %}
<div class="logo"><img src="/assets/techniti/images/wcww-logo.jpeg"></div>
"""

CERTIFICATE = STYLE + """<div class="wcww-doc">""" + HEADER + """
<h1>CERTIFICATE OF APPRECIATION</h1>
<p class="sub">We Can We Will Foundation</p>
<div style="text-align:center"><div class="name">{{ doc.full_name }}</div></div>
<p class="body" style="text-align:center">
for completing <b>{{ doc.total_hours|round(1) }} hours</b> of volunteering with us
{% if doc.joining_date %} from {{ frappe.format(doc.joining_date, "Date") }}{% endif %}
to {{ frappe.format(doc.graduation_date or frappe.utils.nowdate(), "Date") }}{% if types %} in {{ types|join(", ") }}{% endif %}.
<br>Thank you for the time and care you gave to the children and families we serve.
</p>
<table style="width:100%; margin-top:60px"><tr>
<td><div class="line" style="border-top:1px solid #1d2b36;width:220px;padding-top:4px">{{ s.lor_signatory }}<br>{{ s.lor_signatory_designation }}</div></td>
<td style="text-align:right">GR No. {{ doc.gr_number }}</td>
</tr></table>
</div>
"""

LOR = STYLE + """<div class="wcww-doc">""" + HEADER + """
<p style="text-align:right">{{ frappe.format(doc.graduation_date or frappe.utils.nowdate(), "Date") }}</p>
<h1 style="font-size:22px">LETTER OF RECOMMENDATION</h1>
<p class="body">To whom it may concern,</p>
<p class="body">
It is my pleasure to recommend <b>{{ doc.full_name }}</b>, who volunteered with the We Can We Will Foundation
{% if doc.joining_date %}from {{ frappe.format(doc.joining_date, "Date") }} {% endif %}to
{{ frappe.format(doc.graduation_date or frappe.utils.nowdate(), "Date") }} and completed
<b>{{ doc.total_hours|round(1) }} approved hours</b> of service{% if types %}, in {{ types|join(", ") }}{% endif %}.
</p>
<p class="body">
During this time {{ doc.first_name }} showed commitment, reliability and real care for the children and families we work with.
{% if doc.profession %}Alongside {{ doc.profession }}, {{ doc.first_name }} {% else %}{{ doc.first_name }} {% endif %}made time for our
programmes regularly and worked well with our team and fellow volunteers.
</p>
<p class="body">
I recommend {{ doc.first_name }} without reservation and wish them every success. Please feel free to contact us for any further information.
</p>
<div class="sign"><div class="line">{{ s.lor_signatory }}<br>{{ s.lor_signatory_designation }}, We Can We Will Foundation</div></div>
<p class="body" style="margin-top:30px; font-size:12px; color:#5a6b77">Volunteer GR No. {{ doc.gr_number }}</p>
</div>
"""

PRINT_FORMATS = {"Volunteer Certificate": CERTIFICATE, "Volunteer LOR": LOR}
