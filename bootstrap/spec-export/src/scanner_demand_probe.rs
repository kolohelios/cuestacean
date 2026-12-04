//! Experimental demand profile. No public exporter or seed route selects it.
use super::*;

impl Evaluator<'_> {
    fn empty_else(&self, id: Id) -> Option<(Id, Id, Id)> {
        let Expr::Or(mark, open) = self.doc.nodes[id] else {
            return None;
        };
        let Expr::Marked(empty) = self.doc.nodes[mark] else {
            return None;
        };
        match (&self.doc.nodes[empty], &self.doc.nodes[open]) {
            (Expr::List(a, None), Expr::List(b, Some(tail)))
                if a.is_empty()
                    && b.is_empty()
                    && matches!(self.doc.nodes[*tail], Expr::Ref(_)) =>
            {
                Some((mark, empty, open))
            }
            _ => None,
        }
    }

    pub(super) fn admit_scanner_probe(&mut self) -> Result<(), Error> {
        let [root] = self.doc.roots.as_slice() else {
            return Err(Error::Unsupported("one scanner root required"));
        };
        let Expr::And(schema, body) = self.doc.nodes[*root] else {
            return Err(Error::Unsupported("scanner root requires a schema meet"));
        };
        if !matches!(&self.doc.nodes[schema], Expr::Ref(name) if name == "#ScanProgram") {
            return Err(Error::Unsupported("scanner root requires #ScanProgram"));
        }
        let mut pending = vec![body];
        while let Some(id) = pending.pop() {
            self.step(1)?;
            match &self.doc.nodes[id] {
                Expr::Struct(fields) => pending.extend(fields.iter().map(|(_, child)| *child)),
                Expr::List(items, None) => pending.extend(items),
                Expr::Literal(value) => {
                    Self::literal_type(value)?;
                }
                _ => return Err(Error::Unsupported("literal scanner program required")),
            }
        }
        let mut admitted_marks = BTreeSet::new();
        for node in &self.doc.nodes {
            self.step(1)?;
            match node {
                Expr::Struct(fields) => {
                    for (label, child) in fields {
                        self.step(1)?;
                        if label == "else"
                            && let Some((mark, _, _)) = self.empty_else(*child)
                        {
                            admitted_marks.insert(mark);
                        }
                    }
                }
                Expr::List(..)
                | Expr::Ref(_)
                | Expr::Literal(_)
                | Expr::Type(_)
                | Expr::And(..)
                | Expr::Or(..)
                | Expr::Optional(_)
                | Expr::UpperBound(_)
                | Expr::SingleScalarPattern
                | Expr::NotEqual(_)
                | Expr::Marked(_) => {}
                _ => return Err(Error::Unsupported("scanner schema syntax")),
            }
        }
        for (id, node) in self.doc.nodes.iter().enumerate() {
            self.step(1)?;
            if matches!(node, Expr::Marked(_)) && !admitted_marks.contains(&id) {
                return Err(Error::Unsupported("scanner else preference only"));
            }
        }
        Ok(())
    }

    pub(super) fn scanner_else(&mut self, mut terms: Vec<Term>) -> Result<Vec<Term>, Error> {
        // A field receives both original schema and literal candidate terms.
        // Preserve groups and select only for this one demand. The preferred
        // empty list is incompatible with every fixed nonempty candidate.
        self.step(terms.len())?;
        let mut slots = terms.iter().enumerate().filter_map(|(index, term)| {
            self.empty_else(term.id)
                .map(|(_, empty, open)| (index, empty, open))
        });
        let Some((index, empty, open)) = slots.next() else {
            return Ok(terms);
        };
        if slots.next().is_some() {
            return Err(Error::Unsupported("multiple scanner preferences"));
        }
        self.step(terms.len())?;
        let mut explicit = None;
        for (at, term) in terms.iter().enumerate() {
            if at == index {
                continue;
            }
            let Expr::List(items, None) = &self.doc.nodes[term.id] else {
                return Err(Error::Conflict);
            };
            if explicit.replace(items.len()).is_some() {
                return Err(Error::Unsupported("multiple scanner else candidates"));
            }
        }
        terms[index].id = if explicit.unwrap_or(0) == 0 {
            empty
        } else {
            open
        };
        Ok(terms)
    }
}
