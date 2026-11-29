# Kage Study Planner: design brief

## What it is

A free planner that shares your study hours across your exams. You say how many hours a day you
can study, add each subject with its exam date and how hard it feels, and get a day-by-day plan,
total hours per subject and a chart.

The one thing only this product does: **it gives the next exam a little more.** Harder subjects
get more time, and a subject counts 1.5 times in the last 7 days before its exam. Every day still
adds up to the hours you entered.

Why not just divide the hours yourself? Because the answer changes every day as exams pass and
others come close, and because the plan goes further than the arithmetic: it becomes a timetable
by the clock in the study method you choose (Pomodoro, long focus or no breaks), a calendar file
that reminds you on your phone, and a line that shows what the rules changed against an equal
split. Beside the plan sit a reminder calendar and a record of what you have done.

## Who it is for, and where they are

Anyone with exams coming up: school students, university students, adults taking certification
exams. They are usually on a phone, often late in the evening, often a little anxious, with a
printed or screenshotted exam timetable next to them. They want an answer to one question:
"what do I study today?"

## What each surface must do

| Surface | Mode | Job |
|---|---|---|
| Home (the landing tab) | Persuade | In one screen: say what Kage does, show a real plan it made, and send the visitor to the planner |
| Planner | Operate | Enter hours and exams, choose a study method, fix mistakes quickly, read the plan and the timetable |
| Calendar | Operate | Save reminders, see exams, reminders and activities on a month grid, take them to the phone |
| Activities | Operate | Note what you did, so it is not forgotten |
| How it works | Read | The three rules and one example to try |
| Page not found | Read | Say what happened and offer the way back |

## Voice

Short, warm, specific, second person. No exclamation marks, no jargon, no promises about grades.
Controls name their action ("Build my plan"). Errors name the problem and how to fix it.

## Constraints

- One Gradio app, one process. The landing page is a tab, not a separate site.
- The university brief counts the controls, so every control is listed in the requirements
  sheet: the Planner has 5 text boxes, 2 radio groups, 3 buttons and 9 outputs; Calendar and
  Activities add 6 text boxes, 2 lists, 6 buttons and 6 outputs. The landing page adds links,
  never Gradio buttons or inputs. A new control means updating that sheet.
- Reminders and activities are kept in the student's own browser. There are no accounts and no
  server database. A web page cannot ring when it is closed, so reminders also leave as a
  calendar file with alarms.
- Every number on the landing page comes from running the real planner code.
- Works from 360 px wide, by keyboard, in light and dark mode, with reduced motion.
- No request to any other website: the font and icons are served from `static/`.

## Not this

Purple or multi-colour gradients, emoji as icons, a card around everything, stock illustrations,
decorative motion, invented statistics or testimonials, a footer of framework links.
