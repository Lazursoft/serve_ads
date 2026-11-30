import frappe

def update_website_context(context):
    #Only run on /lms routers to avoid unnecessary DB queries on other pages
    path =getattr(frappe.request, "path","") or ""
    if not path.startswith("/lms"):
        return

    user = frappe.session.user
    ad_free_roles = {"Administrator", "System Manager","Paid Customer", "Premium Customer"}
    is_ad_free = False
    # 1. Ad=free for Admins, Paid Customers, and Premium Customers themselves
    if user != "Guest":
        user_roles = set(frappe.get_roles(user))
        if user_roles.intersection(ad_free_roles):
            is_ad_free = True


    # 2 Ad-free for logged-in students ENROLLED in a Premium Customer's course or batch
    if not is_ad_free and user != "Guest":
        parts = path.split("/")

        if path.startswith("/lms/courses/") and len(parts) > 3 and parts[3]:
            course_name = parts[3]
            if frappe.db.exists("LMS Enrollment", {"course": course_name, "member": user}):
                instructors = frappe.get_all(
                        "Course Instructor", filters={"parent": course_name}, pluck="instructor"
                        )
                        if instructors and frappe.db.exists(
                                "Has Role",
                                {"parent": ["in", instructors], "parenttype": "User", "role": "Premium Customer"},
                            ):
                                is_ad_free = True

        elif path.startswith("/lms/batches/") and len(parts) > 3 and parts[3]:
            batch_name = parts[3]
            if frappe.db.exists("LMS Batch Enrollment", {"batch": batch_name, "member":user}):
                instructors = frappe.get_all(
                        "Course Instructor", filters={"parent": batch_name}, pluck="instructor"
                        )
                if instructors and frappe.db.exists(
                        "Has Role",
                        {"parent": ["in", instructors], "parenttype": "User", "role": "Premium Customer"},
                    ):
                        is_ad_free = True

    # 3. Inject the script tag automatically before </body> if not ad-free
    if not is_ad_free:
        script_tag = '<script src-"/sponsors/sponsor.js" defer></script>'
        existing_body_include = context.get("body_include") or ""
        context["body_include"] = f"{existing_body_include}\n{script_tag}"
