import pandas as pd, re
from reportlab.platypus import *
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
S=getSampleStyleSheet(); S['BodyText'].fontSize=9.3; S['BodyText'].leading=12.2
H=lambda t:Paragraph(t,S['Heading2']); P=lambda t:Paragraph(t,S['BodyText'])
B=lambda items:[Paragraph(i,S['BodyText'],bulletText='•') for i in items]
def T(rows,w=None):
    t=Table([[Paragraph(str(c),S['BodyText']) for c in r] for r in rows],colWidths=w,repeatRows=1)
    t.setStyle(TableStyle([('GRID',(0,0),(-1,-1),.4,colors.grey),('BACKGROUND',(0,0),(-1,0),colors.HexColor('#e8eef7')),('VALIGN',(0,0),(-1,-1),'TOP')]));return t
def build(name,story,m=45): SimpleDocTemplate(name,pagesize=A4,leftMargin=m,rightMargin=m,topMargin=36,bottomMargin=36).build(story)

memo=[Paragraph('CFO memo: Night Owl delivery',S['Title']),
P('Basis: 8 weeks since launch (28 Sep to 22 Nov 2026), cleaned delivered orders.'),
H('Decision'),P('<b>Nights are losing cash today. Stop free night delivery now. Keep the night window only on a 6-week leash.</b>'),
*B(['Charge Rs 25 to all night orders.','Trial 2 night stores instead of 4 in Gurugram and Hyderabad.','After 6 weeks, close nights in any city whose night margin, including store cost, is still negative.']),
H('Evidence'),
*B(['<b>Night orders lose Rs 21.5 each</b> (day orders make Rs 97.2), Rs 6.3 lakh in total. They make Rs 48.7 before the Rs 2,300 store-night cost, but cover it only at about 47 orders per store-night; actual is 33. Hyderabad (-52.1) and Gurugram (-50.7) are far worse than Mumbai (-9.4) and Bengaluru (-1.8).',
'<b>Free delivery does not pay.</b> Randomised test: night orders per user +14.9%, but margin per user across all orders, before store cost, fell Rs 7.5 (-2.0%; 95% CI Rs -13.8 to -1.2). It did not measurably bring in new night users (conversion +0.35 points, CI -0.43 to +1.14).',
'<b>No sign it builds a lasting habit.</b> The lift fell from +37% in week 1 to 0% in week 8. Night users\u2019 daytime ordering did not rise relative to other users (-0.05 orders per user, CI -0.11 to +0.01).']),
H('What the plan could be worth (estimate, not a test result)'),
P('At the control group\u2019s weeks 5-8 ordering rate and the Rs 25 fee, the plan gives about <b>Rs +900 to +3,000 per night</b> across four cities, against roughly Rs -11,500 per night actually lost in recent weeks. The low end assumes the two smaller cities keep only 80% of demand with half the stores; at that level each of them is still slightly negative.'),
H('Risks'),
*B(['Removing a perk people already have was not tested; they may order less than the control group did.',
'We have no store locations. Fewer stores may break the 10-minute promise or lose more than 20% of demand.',
'Bengaluru and Mumbai would be only just positive (Rs 6.6 and Rs 1.8 per order). Deducting refunds in full would move the current night loss from Rs 21.5 to Rs 34.4.',
'Night delivery itself had no control group, so its effect on retention is unknown. 8 weeks is short.'])]
build('docs/cfo_memo.pdf',list(memo))

eff=pd.read_csv('outputs/experiment_effects.csv'); wk=pd.read_csv('outputs/experiment_weekly.csv'); log=open('outputs/analysis_log.txt').read()
ans=[['#','Question','Answer'],[1,'Delivered orders, all 16 weeks','316,981'],
[2,'Net GMV since launch (Rs)','Bengaluru 32,123,771.74; Mumbai 29,164,027.49; Gurugram 17,017,372.66; Hyderabad 16,815,852.52'],
[3,'Night share of orders','16.89%'],[4,'AOV night / day (Rs)','475.08 / 575.30'],[5,'On-time night / day','80.31% / 66.58%'],
[6,'Contribution margin per order night / day (Rs)','-21.52 / 97.17'],[7,'Most negative night city','Hyderabad (-52.14)'],
[8,'Night repeat rate','85.72% of 8,968 night customers'],[9,'Refund rate night / day','2.72% / 1.81%'],
[10,'Duplicate rows removed','3,702'],[11,'Raw UTC rows','102,224'],[12,'Night orders per assigned user: free / control; lift','0.7467 / 0.6501; +14.86%']]
r=[Paragraph('Zippto Night Owl: analysis report',S['Title']),H('1. Data quality'),
T([['Issue','Rows affected','Fix'],
['Duplicate (order_id, status): 2,155 within one source, 1,547 across sources','3,702 extra copies','Keep one. All pairs match to the second once in IST, with equal GMV.'],
['City variants (13 spellings, case, trailing spaces)','102,359 raw rows','Map to 4 cities; all agree with the store\u2019s city.'],
['legacy_pos stamps UTC, app stamps IST','102,224 raw rows','Add 5:30 to legacy_pos before any date or hour filter.'],
['Test orders (is_test, customer C_TEST_QA, Rs 1)','917 raw; 900 after de-duplication','Removed.'],
['Refunds are negative rows, id ending -R, stamped 6 h after the order','10,128 raw; 10,005 kept','Join to parent; date by the parent order. Never counted as orders.'],
['Cancelled orders (not an error)','8,661 after cleaning','Excluded.']],[210,95,200]),Spacer(1,6),
T([['Stage','Rows'],['Raw','340,249'],['After de-duplication','336,547'],['After removing tests','335,647'],['Delivered orders (refund and cancelled rows excluded)','316,981']],[300,100]),
H('2. Unit economics'),P('Margin = 0.22 x (GMV - discount) + delivery fee - rider cost by hour - Rs 7 packaging - (Rs 2,300 / orders in that store-night). 16 night stores x 56 nights = 896 store-nights; none was empty after cleaning, though the query handles empty ones. Refunds are not deducted, following the cost sheet definition.'),
T([['Since launch, Rs per order','00-02','02-04','06-12','12-18','18-22','22-24'],['Net revenue','113.6','114.0','138.6','139.4','138.8','139.0'],['Rider + packaging','65','65','41','41','41','49'],['Store','70.1','70.6','0','0','0','0'],['Margin','-21.5','-21.6','97.6','98.4','97.8','90.0'],['Orders','21,077','8,266','30,545','49,634','49,548','14,656']]),Spacer(1,6),
T([['City','Night margin/order','Day margin/order'],['Bengaluru','-1.8','97.0'],['Mumbai','-9.4','97.1'],['Gurugram','-50.7','97.6'],['Hyderabad','-52.1','97.1']],[140,130,130]),
P('<b>Night orders are not margin-positive.</b> Day margin carries no fixed store cost because the data has none for daytime, so day and night are not like for like.'),
P('Sensitivity, night / day: deducting 22% of refunds gives -24.4 / 94.9; deducting refunds in full gives -34.4 / 86.8.'),
H('3. The 12 questions'),P('Queries: sql/02_questions.sql, reproduced with output in outputs/answers.md and in the appendix below.'),T(ans,[28,188,286]),
H('4. Experiment: free night delivery (Rs 0) v. control (Rs 25)'),
P('<b>Randomisation.</b> 21,098 free / 20,902 control (sample ratio p = 0.34). City mix p = 0.49; pre-launch orders p = 0.83; pre-launch GMV p = 0.53. Signup date differs (p = 0.009), but the standardised difference is small (0.026). Adjusting for signup date, pre-launch orders and city barely changes the results: night orders +0.097 per user (+/-0.030), all orders +0.133 (+/-0.054), variable margin Rs -7.1 (+/-5.2).'),
T([['Metric','Control','Free','Difference (95% CI)','p']]+[[x.metric,f'{x.control:.3f}',f'{x.free:.3f}',f'{x["diff"]:.3f} ({x.ci_low:.3f} to {x.ci_high:.3f})','<0.001' if x.p<.001 else f'{x.p:.3f}'] for _,x in eff.iterrows()],[175,55,55,165,50]),
P('All assigned users are in every per-user measure. AOV and per-order margins cover only people who ordered, so they are not purely randomised comparisons; they use user-level (delta method) errors. Variable margin excludes store cost, which is shared and fixed. p-values are not corrected for multiple comparisons.'),
H('Novelty check'),T([['Week since launch','Control','Free','Lift % (approx. 95% CI)']]+[[int(x.week),f'{x.control:.4f}',f'{x.free:.4f}',f'{x.lift_pct:.1f} ({x.ci_low:.1f} to {x.ci_high:.1f})'] for _,x in wk.iterrows()],[100,80,80,180]),
P('The gap shrinks steadily (difference in per-user weekly slope p < 0.001). The 8-week average of +14.9% therefore overstates what to expect from now on. Lift intervals treat the control mean as fixed.'),
P('<b>Could the result be wrong?</b> Both arms share stores and riders, so one can affect the other. Users may know about each other\u2019s offer. The test measures granting the waiver, not withdrawing it. Eight weeks cannot show whether the lift stays at zero.'),
H('5. Bonus'),P('<b>Do night users order more by day?</b> Barely differ: 3.439 v. 3.437 day orders per user since launch. Night users already ordered slightly more before launch (3.454 v. 3.399); relative change -0.053 (+/-0.061). This is observational, since users choose whether to order at night.'),
P('<b>Night repeat rate</b> (86%) is not by itself proof of a habit. Weekly night buyers in the free group fell from 1,809 to 1,461; control moved from 1,382 to 1,498.'),
P('<b>4-week forecast (23 Nov to 20 Dec):</b> about 3,570 night orders a week (Bengaluru 1,211; Mumbai 1,104; Gurugram 642; Hyderabad 613). Weekday pattern on a 28-day average; 2-week backtest error 3.7% daily, against 3.9% for repeating the last week, so it is only slightly better than naive. It assumes no trend or holidays and keeps the current fee mix. File: outputs/night_forecast.csv.'),
H('6. AI judgment'),
P('<b>Where AI helped:</b> an AI assistant (Claude) profiled the data, wrote the SQL, statistics, dashboard and drafts.'),
P('<b>How it was checked:</b> the 12 answers were recomputed in separate pandas code from the raw files (verify.py) and matched. The IST conversion was checked against duplicate pairs and the hourly pattern. The dashboard was run with automated filter tests. Limit: the same AI wrote both versions, so a shared wrong definition would pass.'),
P('<b>Where it was wrong:</b> it planned to measure whether nights lift daytime demand by comparing customers whose "home store" is night-enabled with those whose is not. That design was invalid: most customers order from 4 or more stores, and night ordering was the same in both groups (0.70 per user). It was dropped. Separately, the first pipeline run mixed decimal and float types and crashed the economics script.'),
PageBreak(),H('Appendix: queries'),P('Cleaning is in sql/01_clean.sql.'),Preformatted(open('sql/02_questions.sql').read(),S['Code'],maxLineLength=85,newLineChars='')]
build('docs/report.pdf',memo+[PageBreak()]+r)
