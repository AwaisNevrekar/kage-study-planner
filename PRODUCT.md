# Kage Study Planner: design brief

## What it is

A free planner that shares your study hours across your exams. You say how many hours a day you
can study, add each subject with its exam date and how hard it feels, and get a day-by-day plan,
total hours per subject and a chart.

The one thing only this product does: **it gives the next exam a little more.** Harder subjects
get more time, and a subject counts 1.5 times in the last 7 days before its exam. Every day still
adds up to the hours you entered.

## Who it is for, and where they are

Anyone with exams coming up: school students, university students, adults taking certification
exams. They are usually on a phone, often late in the evening, often a little anxious, with a
printed or screenshotted exam timetable next to them. They want an answer to one question:
"what do I study today?"

## What each surface must do

| Surface | Mode | Job |
|---|---|---|
| Home (the landing tab) | Persuade | In one screen: say what Kage does, show a real plan it made, and send the visitor to the planner |
| Planner | Operate | Enter hours and exams, fix mistakes quickly, read the plan |
| How it works | Read | The three rules and one example to try |
| Page not found | Read | Say what happened and offer the way back |

## Voice

Short, warm, specific, second person. No exclamation marks, no jargon, no promises about grades.
Controls name their action ("Build my plan"). Errors name the problem and how to fix it.

## Constraints

- One Gradio app, one process. The landing page is a tab, not a separate site.
- The university brief counts the controls: 4 text boxes, 1 radio group, 3 buttons, 6 outputs.
  The landing page adds links, never Gradio buttons or inputs.
- Every number on the landing page comes from running the real planner code.
- Works from 360 px wide, by keyboard, in light and dark mode, with reduced motion.
- No request to any other website: the font and icons are served from `static/`.

## Not this

Purple or multi-colour gradients, emoji as icons, a card around everything, stock illustrations,
decorative motion, invented statistics or testimonials, a footer of framework links.
