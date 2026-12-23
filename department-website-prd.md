# Department Website — Working PRD

**Status:** Reviewed; stakeholder decisions recorded on December 21, 2026  
**Last updated:** December 21, 2026

## Readiness assessment

**Current readiness: 9/10**

The core purpose, users, main areas, posting permissions, notification behavior, faculty approval, post deletion, and attachment expiry are now defined. See Section 13 for the decisions recorded on December 21, 2026. Trial details and the server location remain open, so the PRD is not yet ready for complete technical design.

## 1. Purpose

Create a responsive website for the department that brings official communication into one place. It will help the department share attendance updates, exam information, opportunities, and staff announcements, replacing the department WhatsApp group as the channel for official communication.

## 2. Users and permissions

| User | Can view | Can post |
|---|---|---|
| Student | Department information | No |
| Faculty | Department information | Yes |
| HOD | Department information | Yes |

Faculty and the HOD can both post and view department information. Students can view information but cannot post.

Only faculty and the HOD can make changes to posts. A faculty member can edit or delete their own posts. The HOD can edit or delete posts made by faculty as well as the HOD's own posts.

**Faculty approval:** A new faculty account cannot post until the HOD approves it. The account can view department information while it waits. The HOD approves the account once, and the backend records who approved it and when.

**Deleted posts:** When faculty or the HOD deletes a post, students no longer see it. The post record and its history are kept for audit. No new student notification is sent.

## 3. Main areas

The three primary information areas are:

1. **Attendance**
2. **Exam Information**
3. **Opportunities**

The website will also include **Announcements**, where students can see instructions and notices posted by faculty or the HOD. Class or venue changes, reminders, and similar updates belong under Announcements.

The website will also have a separate **Notifications** section.

Posts may include text, links, and attachments in PDF, DOCX, JPG/JPEG, or PNG format. Each attachment can be up to 10 MB.

Every attachment is removed six months after upload. What happens then depends on the area:

| Area | After six months |
|---|---|
| Attendance | The file and the post are both removed. |
| Exam Information | The file and the post are both removed. |
| Opportunities | The file is removed. The post stays, and the file is marked unavailable on the post. |
| Announcements | The file is removed. The post stays, and the file is marked unavailable on the post. |

If a post fails to publish, the author must be able to try again. Attendance can be entered as free text for now.

## 4. Attendance posts

Attendance will be shared as a short text post, similar to a comment. A faculty member or the HOD writes:

- Date
- Class name
- Number of students absent

For now, attendance details can be typed freely rather than entered into separate required fields.

All students can view every attendance post.

## 5. Exam Information

This area will contain exam-related information and updates, including:

- Exam date announcements and changes
- Exam fee information and reminders
- Exam seating plans
- Other exam-related updates

Exam information can be posted flexibly as text and/or links, like opportunities, rather than through a fixed form.

## 6. Opportunities

This area will contain opportunities available for students to pursue. Faculty or the HOD can share opportunities that they learn about, instead of posting them in WhatsApp. Examples include:

- Internships and jobs
- Hackathons and competitions
- Scholarships
- Other relevant opportunities

Opportunity posts should be flexible: faculty or the HOD can write a short post, share a link, attach files or images, or combine these. A fixed set of required fields has not been requested.

## 7. Announcements

Announcements is a separate area for instructions and notices posted by faculty or the HOD. It can include class changes, venue changes, reminders, and similar department updates. Both faculty and the HOD can post announcements. New announcements create student notifications on the website.

## 8. Notifications

When faculty or the HOD publishes a new post in any information area—Attendance, Exam Information, Opportunities, or Announcements—students should receive an in-website notification. Notifications will also have a separate section on the website.

Past notifications should remain available in the website Notifications section so students can find them later. Notifications for new posts are on for all students; students cannot turn off selected notification types.

## 9. Platforms and sign-in

- The website must work in current desktop and mobile browsers, with a responsive layout.
- Users should sign in with college accounts, and the website should assign the agreed roles (student, faculty, and HOD) based on those accounts. The exact email rules are in the TRD.
- The HOD address `hodcseds@rgmcet.edu.in` becomes the HOD account on first sign-in. No manual setup step is needed.

## 10. Decisions still open

- The server, database, and file storage location. This is a College IT decision. The plan stays neutral about the provider until College IT confirms.
- The trial group, duration, and criteria for wider release (Section 11).
- Who reviews an account that does not match an approved email pattern.

Settled decisions are in Section 13.

## 11. Rollout

The website will first be tried by a small group. It will not be made available to everyone at the beginning. The trial group, duration, and criteria for wider release are not yet decided.

## 12. QA acceptance checklist

Use these checks to confirm the website matches the agreed requirements:

| ID | Check | Expected result |
|---|---|---|
| QA-01 | Sign in using a student college account | User is assigned the student role and can view department posts. |
| QA-02 | Try to create, edit, or delete a post as a student | The action is not allowed. |
| QA-03 | Create a post as faculty | The post can be published in Attendance, Exam Information, Opportunities, or Announcements. |
| QA-04 | Edit or delete a faculty member's own post | The faculty member can make the change. |
| QA-05 | Try to edit or delete another faculty member's post as faculty | The action is not allowed. |
| QA-06 | Edit or delete a faculty post as the HOD | The HOD can make the change. |
| QA-07 | Create a post as the HOD | The HOD can publish in the information areas. |
| QA-08 | View an attendance post as a student | It is visible to students and can contain the date, class name, and number absent as free text. |
| QA-09 | Publish a new post in any information area | The alert appears in the website Notifications section. |
| QA-10 | Open the Notifications section later | Previously received notifications remain available. |
| QA-11 | Attach a PDF, DOCX, JPG/JPEG, or PNG file up to 10 MB | The attachment can be included in a post. |
| QA-12 | Attach a file larger than 10 MB | The website rejects it with a clear message. |
| QA-13 | Simulate a post publishing failure | The author can retry publishing. |
| QA-14 | Use the website on desktop and mobile browsers | The agreed core features work at desktop and mobile screen sizes. |
| QA-15 | Sign in with a new name-style faculty account and try to post | The account can view posts but cannot post until the HOD approves it. |
| QA-16 | Approve a waiting faculty account as the HOD | The faculty member can post after approval. The approver and the time are recorded. |
| QA-17 | View an Attendance or Exam Information post whose file is older than six months | The post and its file are both removed from the student feed. |
| QA-18 | View an Opportunities or Announcements post whose file is older than six months | The post stays, and the file is marked unavailable. |
| QA-19 | Delete a post as faculty or the HOD | The post leaves the student feed, the record is kept for audit, and no new notification is sent. |

The college account role mapping should be supplied to QA by the team configuring sign-in; exact email patterns are in the TRD.

## 13. Decisions recorded on December 21, 2026

| Topic | Decision |
|---|---|
| Faculty rights | The HOD approves each faculty account before it can post. |
| Deleted posts | A deleted post is hidden from students and kept for audit. |
| Attachment expiry | Files are removed after six months in all four areas. Attendance and Exam Information posts are removed with the file. Opportunities and Announcements posts stay, with the file marked unavailable. |
| First HOD account | The backend makes the account HOD from `hodcseds@rgmcet.edu.in` on first sign-in. |
| Server and storage location | Still open. College IT decides. |
