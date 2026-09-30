"""/ — clinic website home: who we are, what we offer, who treats you, how to book."""

from clinic_portal import website

no_cache = 0  # same HTML for every visitor: served from the page cache (cleared by cms.clear_cache)
sitemap = 1


def get_context(context):
	return website.build_context(
		context, "home", scripts=("home.js",),
		description="مجمع توكير الطبي في شمال الرياض: طب الأسنان العام، جراحة الفم، علاج الجذور، التقويم، الزراعة، "
		"التعويضات، التنظيف، الفينير وطب أسنان الأطفال، إضافة إلى الجلدية والليزر. احجز موعدك إلكترونياً.",
		description_en="2Care Medical Complex in North Riyadh: general dentistry, oral surgery, root canal treatment, orthodontics, implants, crowns & bridges, cleaning, veneers and children's dentistry, plus dermatology and laser. Book online.",
	)
