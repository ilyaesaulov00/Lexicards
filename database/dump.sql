--
-- PostgreSQL database dump
--

\restrict rwEI0xNLD7eV7AnXLfeeEi43a61zbkGrte8ZojXgOIaZgDYWz0jmdLFq9X2SpBm

-- Dumped from database version 18.4
-- Dumped by pg_dump version 18.4

-- Started on 2026-11-22 17:34:38

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET transaction_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

--
-- TOC entry 2 (class 3079 OID 16498)
-- Name: pg_trgm; Type: EXTENSION; Schema: -; Owner: -
--

CREATE EXTENSION IF NOT EXISTS pg_trgm WITH SCHEMA public;


--
-- TOC entry 5126 (class 0 OID 0)
-- Dependencies: 2
-- Name: EXTENSION pg_trgm; Type: COMMENT; Schema: -; Owner: -
--

COMMENT ON EXTENSION pg_trgm IS 'text similarity measurement and index searching based on trigrams';


--
-- TOC entry 259 (class 1255 OID 16700)
-- Name: check_deck_word_languages(); Type: FUNCTION; Schema: public; Owner: -
--

CREATE FUNCTION public.check_deck_word_languages() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
DECLARE
    v_deck_src VARCHAR(10);
    v_deck_tgt VARCHAR(10);
    v_word_src VARCHAR(10);
    v_word_tgt VARCHAR(10);
BEGIN
    SELECT source_language, target_language
    INTO v_deck_src, v_deck_tgt
    FROM decks
    WHERE id = NEW.deck_id;

    SELECT source_language, target_language
    INTO v_word_src, v_word_tgt
    FROM words
    WHERE id = NEW.word_id;

    IF v_deck_src <> v_word_src OR v_deck_tgt <> v_word_tgt THEN
        RAISE EXCEPTION 'Языковая пара слова (% -> %) не совпадает с языковой парой набора (% -> %)',
            v_word_src, v_word_tgt, v_deck_src, v_deck_tgt;
    END IF;

    RETURN NEW;
END;
$$;


SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- TOC entry 227 (class 1259 OID 16671)
-- Name: deck_words; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.deck_words (
    deck_id integer NOT NULL,
    word_id integer NOT NULL,
    "position" integer DEFAULT 0 NOT NULL,
    added_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT deck_words_position_check CHECK (("position" >= 0))
);


--
-- TOC entry 224 (class 1259 OID 16606)
-- Name: decks; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.decks (
    id integer NOT NULL,
    user_id integer NOT NULL,
    title character varying(120) NOT NULL,
    description text,
    source_language character varying(10) NOT NULL,
    target_language character varying(10) NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT chk_decks_different_languages CHECK (((source_language)::text <> (target_language)::text)),
    CONSTRAINT decks_title_check CHECK ((length(TRIM(BOTH FROM title)) > 0))
);


--
-- TOC entry 223 (class 1259 OID 16605)
-- Name: decks_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

ALTER TABLE public.decks ALTER COLUMN id ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.decks_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- TOC entry 220 (class 1259 OID 16579)
-- Name: languages; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.languages (
    code character varying(10) NOT NULL,
    name character varying(50) NOT NULL
);


--
-- TOC entry 222 (class 1259 OID 16589)
-- Name: users; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.users (
    id integer NOT NULL,
    display_name character varying(80) NOT NULL,
    email character varying(255) NOT NULL,
    password_hash character varying(255) NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT users_display_name_check CHECK ((length(TRIM(BOTH FROM display_name)) > 0)),
    CONSTRAINT users_email_check CHECK ((length(TRIM(BOTH FROM email)) > 0))
);


--
-- TOC entry 221 (class 1259 OID 16588)
-- Name: users_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

ALTER TABLE public.users ALTER COLUMN id ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.users_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- TOC entry 226 (class 1259 OID 16638)
-- Name: words; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.words (
    id integer NOT NULL,
    word_text character varying(150) NOT NULL,
    translation character varying(250) NOT NULL,
    transcription character varying(150),
    example text,
    source_language character varying(10) NOT NULL,
    target_language character varying(10) NOT NULL,
    created_by integer,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT chk_words_different_languages CHECK (((source_language)::text <> (target_language)::text)),
    CONSTRAINT words_translation_check CHECK ((length(TRIM(BOTH FROM translation)) > 0)),
    CONSTRAINT words_word_text_check CHECK ((length(TRIM(BOTH FROM word_text)) > 0))
);


--
-- TOC entry 225 (class 1259 OID 16637)
-- Name: words_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

ALTER TABLE public.words ALTER COLUMN id ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.words_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- TOC entry 5120 (class 0 OID 16671)
-- Dependencies: 227
-- Data for Name: deck_words; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.deck_words (deck_id, word_id, "position", added_at) FROM stdin;
1	1	1	2026-11-22 17:21:10.079602+03
1	2	2	2026-11-22 17:21:10.079602+03
2	3	1	2026-11-22 17:21:10.079602+03
\.


--
-- TOC entry 5117 (class 0 OID 16606)
-- Dependencies: 224
-- Data for Name: decks; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.decks (id, user_id, title, description, source_language, target_language, created_at) FROM stdin;
1	1	Программирование	Термины для бэкенда и документации	en	ru	2026-11-22 17:21:10.079602+03
2	2	Базовый немецкий	Слова для старта	de	ru	2026-11-22 17:21:10.079602+03
\.


--
-- TOC entry 5113 (class 0 OID 16579)
-- Dependencies: 220
-- Data for Name: languages; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.languages (code, name) FROM stdin;
en	Английский
ru	Русский
de	Немецкий
es	Испанский
fr	Французский
\.


--
-- TOC entry 5115 (class 0 OID 16589)
-- Dependencies: 222
-- Data for Name: users; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.users (id, display_name, email, password_hash, created_at) FROM stdin;
1	Илья	ilya@example.com	$2b$12$examplehash1	2026-11-22 17:21:10.079602+03
2	Максим	maxim@example.com	$2b$12$examplehash2	2026-11-22 17:21:10.079602+03
\.


--
-- TOC entry 5119 (class 0 OID 16638)
-- Dependencies: 226
-- Data for Name: words; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.words (id, word_text, translation, transcription, example, source_language, target_language, created_by, created_at) FROM stdin;
1	immutable	неизменяемый	[ɪˈmjuːtəbl]	Tuples in Python are immutable.	en	ru	1	2026-11-22 17:21:10.079602+03
2	gift	подарок	[ɡɪft]	Thank you for the gift.	en	ru	1	2026-11-22 17:21:10.079602+03
3	Gift	яд	[ɡɪft]	Dieses Kraut enthält Gift.	de	ru	2	2026-11-22 17:21:10.079602+03
\.


--
-- TOC entry 5127 (class 0 OID 0)
-- Dependencies: 223
-- Name: decks_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.decks_id_seq', 2, true);


--
-- TOC entry 5128 (class 0 OID 0)
-- Dependencies: 221
-- Name: users_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.users_id_seq', 2, true);


--
-- TOC entry 5129 (class 0 OID 0)
-- Dependencies: 225
-- Name: words_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.words_id_seq', 3, true);


--
-- TOC entry 4954 (class 2606 OID 16682)
-- Name: deck_words deck_words_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.deck_words
    ADD CONSTRAINT deck_words_pkey PRIMARY KEY (deck_id, word_id);


--
-- TOC entry 4944 (class 2606 OID 16621)
-- Name: decks decks_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.decks
    ADD CONSTRAINT decks_pkey PRIMARY KEY (id);


--
-- TOC entry 4937 (class 2606 OID 16587)
-- Name: languages languages_name_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.languages
    ADD CONSTRAINT languages_name_key UNIQUE (name);


--
-- TOC entry 4939 (class 2606 OID 16585)
-- Name: languages languages_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.languages
    ADD CONSTRAINT languages_pkey PRIMARY KEY (code);


--
-- TOC entry 4942 (class 2606 OID 16603)
-- Name: users users_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.users
    ADD CONSTRAINT users_pkey PRIMARY KEY (id);


--
-- TOC entry 4952 (class 2606 OID 16654)
-- Name: words words_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.words
    ADD CONSTRAINT words_pkey PRIMARY KEY (id);


--
-- TOC entry 4955 (class 1259 OID 16696)
-- Name: idx_deck_words_deck_position; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_deck_words_deck_position ON public.deck_words USING btree (deck_id, "position");


--
-- TOC entry 4956 (class 1259 OID 16697)
-- Name: idx_deck_words_word_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_deck_words_word_id ON public.deck_words USING btree (word_id);


--
-- TOC entry 4945 (class 1259 OID 16693)
-- Name: idx_decks_user_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_decks_user_id ON public.decks USING btree (user_id);


--
-- TOC entry 4946 (class 1259 OID 16695)
-- Name: idx_words_created_by; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_words_created_by ON public.words USING btree (created_by);


--
-- TOC entry 4947 (class 1259 OID 16694)
-- Name: idx_words_languages; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_words_languages ON public.words USING btree (source_language, target_language);


--
-- TOC entry 4948 (class 1259 OID 16699)
-- Name: idx_words_translation_trgm; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_words_translation_trgm ON public.words USING gin (translation public.gin_trgm_ops);


--
-- TOC entry 4949 (class 1259 OID 16698)
-- Name: idx_words_word_text_trgm; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_words_word_text_trgm ON public.words USING gin (word_text public.gin_trgm_ops);


--
-- TOC entry 4940 (class 1259 OID 16604)
-- Name: uq_users_email_lower; Type: INDEX; Schema: public; Owner: -
--

CREATE UNIQUE INDEX uq_users_email_lower ON public.users USING btree (lower((email)::text));


--
-- TOC entry 4950 (class 1259 OID 16670)
-- Name: uq_words_lang_text_translation; Type: INDEX; Schema: public; Owner: -
--

CREATE UNIQUE INDEX uq_words_lang_text_translation ON public.words USING btree (source_language, target_language, lower((word_text)::text), lower((translation)::text));


--
-- TOC entry 4965 (class 2620 OID 16701)
-- Name: deck_words trg_check_deck_word_languages; Type: TRIGGER; Schema: public; Owner: -
--

CREATE TRIGGER trg_check_deck_word_languages BEFORE INSERT OR UPDATE ON public.deck_words FOR EACH ROW EXECUTE FUNCTION public.check_deck_word_languages();


--
-- TOC entry 4963 (class 2606 OID 16683)
-- Name: deck_words deck_words_deck_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.deck_words
    ADD CONSTRAINT deck_words_deck_id_fkey FOREIGN KEY (deck_id) REFERENCES public.decks(id) ON DELETE CASCADE;


--
-- TOC entry 4964 (class 2606 OID 16688)
-- Name: deck_words deck_words_word_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.deck_words
    ADD CONSTRAINT deck_words_word_id_fkey FOREIGN KEY (word_id) REFERENCES public.words(id) ON DELETE CASCADE;


--
-- TOC entry 4957 (class 2606 OID 16627)
-- Name: decks decks_source_language_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.decks
    ADD CONSTRAINT decks_source_language_fkey FOREIGN KEY (source_language) REFERENCES public.languages(code) ON DELETE RESTRICT;


--
-- TOC entry 4958 (class 2606 OID 16632)
-- Name: decks decks_target_language_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.decks
    ADD CONSTRAINT decks_target_language_fkey FOREIGN KEY (target_language) REFERENCES public.languages(code) ON DELETE RESTRICT;


--
-- TOC entry 4959 (class 2606 OID 16622)
-- Name: decks decks_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.decks
    ADD CONSTRAINT decks_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(id) ON DELETE CASCADE;


--
-- TOC entry 4960 (class 2606 OID 16665)
-- Name: words words_created_by_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.words
    ADD CONSTRAINT words_created_by_fkey FOREIGN KEY (created_by) REFERENCES public.users(id) ON DELETE SET NULL;


--
-- TOC entry 4961 (class 2606 OID 16655)
-- Name: words words_source_language_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.words
    ADD CONSTRAINT words_source_language_fkey FOREIGN KEY (source_language) REFERENCES public.languages(code) ON DELETE RESTRICT;


--
-- TOC entry 4962 (class 2606 OID 16660)
-- Name: words words_target_language_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.words
    ADD CONSTRAINT words_target_language_fkey FOREIGN KEY (target_language) REFERENCES public.languages(code) ON DELETE RESTRICT;


-- Completed on 2026-11-22 17:34:39

--
-- PostgreSQL database dump complete
--

\unrestrict rwEI0xNLD7eV7AnXLfeeEi43a61zbkGrte8ZojXgOIaZgDYWz0jmdLFq9X2SpBm

