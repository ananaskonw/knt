package com.serial.mcpbridge.detail;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/** Small expression language for parametric models: numbers, variables, + - * / % ^, comparisons, && || !, a ? b : c, functions. */
public final class Expr {
    private Expr() {}

    public static final String FUNCTIONS = "sin cos tan asin acos atan atan2 (radians), sind cosd (degrees), sqrt abs min max floor ceil round sign exp log pow mod "
            + "clamp(x,lo,hi) lerp(a,b,t) step(edge,x) smoothstep(a,b,x) len(x,y[,z]) noise(x,y[,z]) rand(x[,y[,z]]) if(c,a,b); constants pi tau";

    public interface Node {
        double eval(double[] v);
    }

    /** Variable slots shared by every expression of one build. */
    public static final class Vars {
        public final double[] v = new double[256];
        private final Map<String, Integer> slots = new HashMap<>();

        public int slot(String name) {
            Integer i = slots.get(name);
            if (i == null) {
                if (slots.size() >= v.length) throw new IllegalArgumentException("Too many variables");
                i = slots.size();
                slots.put(name, i);
            }
            return i;
        }

        public boolean has(String name) {
            return slots.containsKey(name);
        }

        public void set(String name, double val) {
            v[slot(name)] = val;
        }

        public Iterable<String> names() {
            return slots.keySet();
        }
    }

    public static Node compile(String src, Vars vars) {
        return new Parser(src, vars).parse();
    }

    private static final class Parser {
        final String s;
        final Vars vars;
        int p;

        Parser(String s, Vars vars) {
            this.s = s;
            this.vars = vars;
        }

        Node parse() {
            Node n = ternary();
            ws();
            if (p < s.length()) throw err("unexpected '" + s.charAt(p) + "'");
            return n;
        }

        IllegalArgumentException err(String m) {
            return new IllegalArgumentException("Expression \"" + s + "\": " + m + " (at position " + p + ")");
        }

        void ws() {
            while (p < s.length() && Character.isWhitespace(s.charAt(p))) p++;
        }

        boolean eat(String t) {
            ws();
            if (s.startsWith(t, p)) {
                p += t.length();
                return true;
            }
            return false;
        }

        boolean peek(String t) {
            ws();
            return s.startsWith(t, p);
        }

        Node ternary() {
            final Node c = or();
            if (eat("?")) {
                final Node a = ternary();
                if (!eat(":")) throw err("expected ':'");
                final Node b = ternary();
                return v -> c.eval(v) != 0 ? a.eval(v) : b.eval(v);
            }
            return c;
        }

        Node or() {
            Node a = and();
            while (eat("||")) {
                final Node l = a, r = and();
                a = v -> (l.eval(v) != 0 || r.eval(v) != 0) ? 1 : 0;
            }
            return a;
        }

        Node and() {
            Node a = cmp();
            while (eat("&&")) {
                final Node l = a, r = cmp();
                a = v -> (l.eval(v) != 0 && r.eval(v) != 0) ? 1 : 0;
            }
            return a;
        }

        Node cmp() {
            final Node l = add();
            if (eat("<=")) { final Node r = add(); return v -> l.eval(v) <= r.eval(v) ? 1 : 0; }
            if (eat(">=")) { final Node r = add(); return v -> l.eval(v) >= r.eval(v) ? 1 : 0; }
            if (eat("==")) { final Node r = add(); return v -> l.eval(v) == r.eval(v) ? 1 : 0; }
            if (eat("!=")) { final Node r = add(); return v -> l.eval(v) != r.eval(v) ? 1 : 0; }
            if (eat("<")) { final Node r = add(); return v -> l.eval(v) < r.eval(v) ? 1 : 0; }
            if (eat(">")) { final Node r = add(); return v -> l.eval(v) > r.eval(v) ? 1 : 0; }
            return l;
        }

        Node add() {
            Node a = mul();
            while (true) {
                if (eat("+")) { final Node l = a, r = mul(); a = v -> l.eval(v) + r.eval(v); }
                else if (eat("-")) { final Node l = a, r = mul(); a = v -> l.eval(v) - r.eval(v); }
                else return a;
            }
        }

        Node mul() {
            Node a = unary();
            while (true) {
                if (eat("*")) { final Node l = a, r = unary(); a = v -> l.eval(v) * r.eval(v); }
                else if (eat("/")) { final Node l = a, r = unary(); a = v -> l.eval(v) / r.eval(v); }
                else if (eat("%")) { final Node l = a, r = unary(); a = v -> fmod(l.eval(v), r.eval(v)); }
                else return a;
            }
        }

        Node unary() {
            if (eat("-")) { final Node a = unary(); return v -> -a.eval(v); }
            if (eat("+")) return unary();
            if (peek("!") && !peek("!=")) { eat("!"); final Node a = unary(); return v -> a.eval(v) == 0 ? 1 : 0; }
            final Node b = primary();
            if (eat("^")) { final Node e = unary(); return v -> Math.pow(b.eval(v), e.eval(v)); }
            return b;
        }

        Node primary() {
            ws();
            if (p >= s.length()) throw err("unexpected end");
            char c = s.charAt(p);
            if (c == '(') {
                p++;
                Node n = ternary();
                if (!eat(")")) throw err("expected ')'");
                return n;
            }
            if (Character.isDigit(c) || c == '.') {
                int st = p;
                while (p < s.length() && (Character.isDigit(s.charAt(p)) || s.charAt(p) == '.')) p++;
                if (p < s.length() && (s.charAt(p) == 'e' || s.charAt(p) == 'E')) {
                    int q = p + 1;
                    if (q < s.length() && (s.charAt(q) == '+' || s.charAt(q) == '-')) q++;
                    if (q < s.length() && Character.isDigit(s.charAt(q))) {
                        p = q;
                        while (p < s.length() && Character.isDigit(s.charAt(p))) p++;
                    }
                }
                final double val;
                try {
                    val = Double.parseDouble(s.substring(st, p));
                } catch (NumberFormatException e) {
                    throw err("bad number");
                }
                return v -> val;
            }
            if (Character.isLetter(c) || c == '_') {
                int st = p;
                while (p < s.length() && (Character.isLetterOrDigit(s.charAt(p)) || s.charAt(p) == '_')) p++;
                String name = s.substring(st, p);
                if (eat("(")) {
                    List<Node> args = new ArrayList<>();
                    if (!eat(")")) {
                        do {
                            args.add(ternary());
                        } while (eat(","));
                        if (!eat(")")) throw err("expected ')'");
                    }
                    return call(name, args.toArray(new Node[0]));
                }
                if (vars.has(name)) {
                    final int slot = vars.slot(name);
                    return v -> v[slot];
                }
                if (name.equals("pi")) return v -> Math.PI;
                if (name.equals("tau")) return v -> 2 * Math.PI;
                List<String> known = new ArrayList<>();
                for (String n : vars.names()) known.add(n);
                throw err("unknown variable '" + name + "' (known: " + known + ")");
            }
            throw err("unexpected '" + c + "'");
        }

        Node call(String f, final Node[] a) {
            int n = a.length;
            switch (f) {
                case "sin": need(f, n, 1); return v -> Math.sin(a[0].eval(v));
                case "cos": need(f, n, 1); return v -> Math.cos(a[0].eval(v));
                case "tan": need(f, n, 1); return v -> Math.tan(a[0].eval(v));
                case "sind": need(f, n, 1); return v -> Math.sin(Math.toRadians(a[0].eval(v)));
                case "cosd": need(f, n, 1); return v -> Math.cos(Math.toRadians(a[0].eval(v)));
                case "asin": need(f, n, 1); return v -> Math.asin(a[0].eval(v));
                case "acos": need(f, n, 1); return v -> Math.acos(a[0].eval(v));
                case "atan": need(f, n, 1); return v -> Math.atan(a[0].eval(v));
                case "atan2": need(f, n, 2); return v -> Math.atan2(a[0].eval(v), a[1].eval(v));
                case "sqrt": need(f, n, 1); return v -> Math.sqrt(a[0].eval(v));
                case "abs": need(f, n, 1); return v -> Math.abs(a[0].eval(v));
                case "floor": need(f, n, 1); return v -> Math.floor(a[0].eval(v));
                case "ceil": need(f, n, 1); return v -> Math.ceil(a[0].eval(v));
                case "round": need(f, n, 1); return v -> Math.rint(a[0].eval(v));
                case "sign": need(f, n, 1); return v -> Math.signum(a[0].eval(v));
                case "exp": need(f, n, 1); return v -> Math.exp(a[0].eval(v));
                case "log": need(f, n, 1); return v -> Math.log(a[0].eval(v));
                case "pow": need(f, n, 2); return v -> Math.pow(a[0].eval(v), a[1].eval(v));
                case "mod": need(f, n, 2); return v -> fmod(a[0].eval(v), a[1].eval(v));
                case "step": need(f, n, 2); return v -> a[1].eval(v) >= a[0].eval(v) ? 1 : 0;
                case "clamp": need(f, n, 3); return v -> Math.max(a[1].eval(v), Math.min(a[2].eval(v), a[0].eval(v)));
                case "lerp": need(f, n, 3); return v -> { double x = a[0].eval(v); return x + (a[1].eval(v) - x) * a[2].eval(v); };
                case "if": need(f, n, 3); return v -> a[0].eval(v) != 0 ? a[1].eval(v) : a[2].eval(v);
                case "smoothstep": need(f, n, 3); return v -> {
                    double e0 = a[0].eval(v), e1 = a[1].eval(v);
                    double t = Math.max(0, Math.min(1, (a[2].eval(v) - e0) / (e1 - e0)));
                    return t * t * (3 - 2 * t);
                };
                case "min":
                    if (n < 1) throw err("min needs arguments");
                    return v -> { double m = a[0].eval(v); for (int i = 1; i < a.length; i++) m = Math.min(m, a[i].eval(v)); return m; };
                case "max":
                    if (n < 1) throw err("max needs arguments");
                    return v -> { double m = a[0].eval(v); for (int i = 1; i < a.length; i++) m = Math.max(m, a[i].eval(v)); return m; };
                case "len":
                    if (n == 2) return v -> Math.hypot(a[0].eval(v), a[1].eval(v));
                    need(f, n, 3);
                    return v -> { double x = a[0].eval(v), y = a[1].eval(v), z = a[2].eval(v); return Math.sqrt(x * x + y * y + z * z); };
                case "noise":
                    if (n == 2) return v -> Hash.noise(a[0].eval(v), a[1].eval(v), 0, 7);
                    need(f, n, 3);
                    return v -> Hash.noise(a[0].eval(v), a[1].eval(v), a[2].eval(v), 7);
                case "rand":
                    if (n == 1) return v -> Hash.unit((int) Math.floor(a[0].eval(v)), 0, 0, 11);
                    if (n == 2) return v -> Hash.unit((int) Math.floor(a[0].eval(v)), (int) Math.floor(a[1].eval(v)), 0, 11);
                    need(f, n, 3);
                    return v -> Hash.unit((int) Math.floor(a[0].eval(v)), (int) Math.floor(a[1].eval(v)), (int) Math.floor(a[2].eval(v)), 11);
                default:
                    throw err("unknown function '" + f + "'. Functions: " + FUNCTIONS);
            }
        }

        void need(String f, int got, int want) {
            if (got != want) throw err(f + " needs " + want + " argument(s)");
        }
    }

    static double fmod(double a, double b) {
        return a - Math.floor(a / b) * b;
    }
}
