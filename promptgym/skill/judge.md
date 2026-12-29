# The judge of skills

a thing is: the folder of `SKILL.md`
width: 2
fault: 1

1. Would an agent take it at the right moment, by the `description` in its front matter alone?
   - 0: there is no description, or it names the skill and says neither what it does nor when it is taken
   - 1: it says what the skill does, or when it is taken, and not both; or it says when in words no user would use
   - 2: it says what the skill does and names the moment: what is asked for, or how things stand
2. Can the steps be followed by someone who knows nothing but this folder?
   - 0: there are no steps, or they say that the thing is to be done and not how
   - 1: there are steps, and at least one leaves open what is to be done or with what
   - 2: every step names an act and what it is done with
3. Is it one capability?
   - 0: it holds several that have nothing to do with one another, or none can be named
   - 1: there is one, and parts that belong to another
   - 2: everything in it serves the one thing it is for
4. Does it say how one sees that it worked?
   - 0: it says nothing of it
   - 1: it says that the outcome is to be checked, and not by what
   - 2: it names what can be looked at, and how that looks when it worked
5. Does everything it leans on stand in it?
   - 0: it leans on files or tools that are not in the folder and does not say where they are had
   - 1: it does so once
   - 2: every file it names is among those shown, and every tool it needs is named as needed, or it needs none
