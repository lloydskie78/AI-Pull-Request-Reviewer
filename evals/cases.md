# Eval inputs for sign-off

60 cases = 30 pairs. Each pair is one real bug-fix commit from a public repo.

- **buggy**: the fix run backwards, so the reviewer is shown a change that (re)introduces the bug.
- **clean**: the fix itself, so the reviewer is shown a correct change.
- Both get the neutral title `Update <file>` and no description. The commit message is never shown to the model.
- The model also receives the whole file after the change (in `cases.jsonl`); only the diffs are shown below.
- A buggy case counts as *found* when a finding lands within 3 lines of the *expected lines*; a clean case is correct only if there are no findings.

| pair | category | repo | license | expected lines (buggy file) | commit |
|---|---|---|---|---|---|
| `loguru-22bccb7` | bug | Delgan/loguru | MIT | 88 | [22bccb7](https://github.com/Delgan/loguru/commit/22bccb728a83655594a9aba8b2c7e5145d28efe3) |
| `loguru-38eea31` | bug | Delgan/loguru | MIT | 413 | [38eea31](https://github.com/Delgan/loguru/commit/38eea314bd2e8bffa6700aa15d91e5e70b498662) |
| `rich-60b064a` | bug | Textualize/rich | MIT | 209-210 | [60b064a](https://github.com/Textualize/rich/commit/60b064a70a9db813e96955b7b344f61f62817f4c) |
| `yarl-5399182` | bug | aio-libs/yarl | Apache-2.0 | 904 | [5399182](https://github.com/aio-libs/yarl/commit/5399182f16dbd0ef6763b1934a01be04938b99b4) |
| `peewee-ec789e8` | bug | coleifer/peewee | MIT | 68-69 | [ec789e8](https://github.com/coleifer/peewee/commit/ec789e8db72fb9d6e4e6210acab3d2c0cee82dad) |
| `cookiecutter-e3dd818` | bug | cookiecutter/cookiecutter | BSD-3-Clause | 238 | [e3dd818](https://github.com/cookiecutter/cookiecutter/commit/e3dd8187655fcee84a256954c80a42809699343c) |
| `cookiecutter-40068d9` | bug | cookiecutter/cookiecutter | BSD-3-Clause | 141 | [40068d9](https://github.com/cookiecutter/cookiecutter/commit/40068d9415df7d25abc0506b9b198df6dfa5632b) |
| `httpx-e63b659` | bug | encode/httpx | BSD-3-Clause | 90 | [e63b659](https://github.com/encode/httpx/commit/e63b6594f2863b7c8274eb0991ebc6cad63661f7) |
| `starlette-1a2f972` | bug | encode/starlette | BSD-3-Clause | 126 | [1a2f972](https://github.com/Kludex/starlette/commit/1a2f97293966f3e6549e4da3d00d526915b03b3b) |
| `faker-d19c40c` | bug | joke2k/faker | MIT | 110 | [d19c40c](https://github.com/joke2k/faker/commit/d19c40cfc312656f2f9f9e25a5d5c29a4de998b1) |
| `more-itertools-b0aa91e` | bug | more-itertools/more-itertools | MIT | 583 | [b0aa91e](https://github.com/more-itertools/more-itertools/commit/b0aa91efbb452eeb8ffa0447047519c6e84d5292) |
| `flask-de8429f` | bug | pallets/flask | BSD-3-Clause | 180 | [de8429f](https://github.com/pallets/flask/commit/de8429ffda8cfb54db175529e2bae72a24e1fa7e) |
| `jinja-2eb4542` | bug | pallets/jinja | BSD-3-Clause | 1002 | [2eb4542](https://github.com/pallets/jinja/commit/2eb4542cbab101910d220229a8f09c94f76c19d1) |
| `werkzeug-0ac9f12` | bug | pallets/werkzeug | BSD-3-Clause | 552-553 | [0ac9f12](https://github.com/pallets/werkzeug/commit/0ac9f126e143498a2357b62e7cdbb0d45f004205) |
| `black-8f4a058` | bug | psf/black | MIT | 95 | [8f4a058](https://github.com/psf/black/commit/8f4a058eeb2c664ef1cc2847d3882fc4a82fe3fa) |
| `requests-1604e20` | bug | psf/requests | Apache-2.0 | 99-100 | [1604e20](https://github.com/psf/requests/commit/1604e20fc87ce212cf3a02474a6d7509b640cbbb) |
| `pluggy-40f3ab1` | bug | pytest-dev/pluggy | MIT | 121-123 | [40f3ab1](https://github.com/pytest-dev/pluggy/commit/40f3ab1293c48d2a149a5328be893dc3fa08b395) |
| `attrs-af9c510` | bug | python-attrs/attrs | MIT | 81-82, 82-83, 87 | [af9c510](https://github.com/python-attrs/attrs/commit/af9c510912ce604a94896cc35c27368d5baf6ae6) |
| `aiohttp-e11d283` | security | aio-libs/aiohttp | Apache-2.0 | 457-458 | [e11d283](https://github.com/aio-libs/aiohttp/commit/e11d2836203a21bec59095498e578d37801027e7) |
| `django-1eb6104` | security | django/django | BSD-3-Clause | 353, 662 | [1eb6104](https://github.com/django/django/commit/1eb6104c5805d55fca4cd6cf9c715521934d45fc) |
| `django-454f44f` | security | django/django | BSD-3-Clause | 169 | [454f44f](https://github.com/django/django/commit/454f44fc8f52d0b925a7661b9809061f257eeac9) |
| `starlette-3214cd0` | security | encode/starlette | BSD-3-Clause | 38, 62-63, 190-191 | [3214cd0](https://github.com/Kludex/starlette/commit/3214cd069e1b3c11628d172df387ded973934db2) |
| `jinja-56a7246` | security | pallets/jinja | BSD-3-Clause | 1143-1144, 1146 | [56a7246](https://github.com/pallets/jinja/commit/56a724644b1ad9cb03745c10cca732715cdc79e9) |
| `tornado-b750522` | security | tornadoweb/tornado | Apache-2.0 | 1050 | [b750522](https://github.com/tornadoweb/tornado/commit/b750522e7567af5db44a9ab7dedb2f89e056877c) |
| `pydantic-2873793` | security | pydantic/pydantic | MIT | 53 | [2873793](https://github.com/pydantic/pydantic/commit/287379323250d4eea6e122189a129ae3313f8d0b) |
| `pip-edd7d0e` | security | pypa/pip | MIT | 20-21, 216-217, 237-238 | [edd7d0e](https://github.com/pypa/pip/commit/edd7d0e9a8e3f8bcd622c777fd8d3b1c590c4296) |
| `cachetools-ffe21c4` | bug | tkem/cachetools | MIT | 55 | [ffe21c4](https://github.com/tkem/cachetools/commit/ffe21c44d3f7de9c7a89870c8cf1fd7aa583a2ae) |
| `tornado-0da761e` | bug | tornadoweb/tornado | Apache-2.0 | 394 | [0da761e](https://github.com/tornadoweb/tornado/commit/0da761e34e61aabede7ce09e99ae31c438864628) |
| `urllib3-9f1b31d` | bug | urllib3/urllib3 | MIT | 763-764, 766, 768 | [9f1b31d](https://github.com/urllib3/urllib3/commit/9f1b31d7daab252962d3400f64c3574c0ccb122f) |
| `werkzeug-ea77c35` | bug | pallets/werkzeug | BSD-3-Clause | 564 | [ea77c35](https://github.com/pallets/werkzeug/commit/ea77c357b8bd6e2dcabb434c12b189bd96a4bb7c) |

## loguru-22bccb7

`loguru/_better_exceptions.py` · bug · Delgan/loguru (MIT) · [22bccb7](https://github.com/Delgan/loguru/commit/22bccb728a83655594a9aba8b2c7e5145d28efe3)
Original commit title (not shown to the model): 'Fix possible truncated source while colorizing traceback in Python 3.12'

**buggy case diff**

```diff
@@ -85,7 +85,7 @@
             _, end_column = end
 
             if start_row != row:
-                source = source[column:]
+                source = source[:column]
                 row, column = start_row, 0
 
             if type_ != tokenize.ENCODING:
```

**clean case diff** (the original fix)

```diff
@@ -85,7 +85,7 @@
             _, end_column = end
 
             if start_row != row:
-                source = source[:column]
+                source = source[column:]
                 row, column = start_row, 0
 
             if type_ != tokenize.ENCODING:
```


## loguru-38eea31

`loguru/_better_exceptions.py` · bug · Delgan/loguru (MIT) · [38eea31](https://github.com/Delgan/loguru/commit/38eea314bd2e8bffa6700aa15d91e5e70b498662)
Original commit title (not shown to the model): 'Fix chained exceptions missing when the exception is falsy (#1567)'

**buggy case diff**

```diff
@@ -410,7 +410,7 @@
 
         seen.add(id(exc_value))
 
-        if exc_value is not None:
+        if exc_value:
             if exc_value.__cause__ is not None and id(exc_value.__cause__) not in seen:
                 yield from self._format_exception(
                     exc_value.__cause__,
```

**clean case diff** (the original fix)

```diff
@@ -410,7 +410,7 @@
 
         seen.add(id(exc_value))
 
-        if exc_value:
+        if exc_value is not None:
             if exc_value.__cause__ is not None and id(exc_value.__cause__) not in seen:
                 yield from self._format_exception(
                     exc_value.__cause__,
```


## rich-60b064a

`rich/cells.py` · bug · Textualize/rich (MIT) · [60b064a](https://github.com/Textualize/rich/commit/60b064a70a9db813e96955b7b344f61f62817f4c)
Original commit title (not shown to the model): 'fix for infinite loop in split_graphemes'

**buggy case diff**

```diff
@@ -207,8 +207,6 @@
             # zero width characters are associated with the previous character
             start, _end, cell_length = spans[-1]
             spans[-1] = (start, index := index + 1, cell_length)
-        else:
-            index = index + 1
 
     return (spans, total_width)
 
```

**clean case diff** (the original fix)

```diff
@@ -207,6 +207,8 @@
             # zero width characters are associated with the previous character
             start, _end, cell_length = spans[-1]
             spans[-1] = (start, index := index + 1, cell_length)
+        else:
+            index = index + 1
 
     return (spans, total_width)
 
```


## yarl-5399182

`yarl/_url.py` · bug · aio-libs/yarl (Apache-2.0) · [5399182](https://github.com/aio-libs/yarl/commit/5399182f16dbd0ef6763b1934a01be04938b99b4)
Original commit title (not shown to the model): 'Avoid host_port_subcomponent crash for empty hosts (#1919)'

**buggy case diff**

```diff
@@ -901,11 +901,7 @@
         """
         if (raw := self.raw_host) is None:
             return None
-        # Encoded authority forms such as ``//user@:8080`` have an
-        # empty host but still expose the explicit port.  Keep the empty
-        # host intact here so the host:port subcomponent can be rendered
-        # as ``:8080`` instead of crashing while checking trailing dots.
-        if raw and raw[-1] == ".":
+        if raw[-1] == ".":
             # Remove all trailing dots from the netloc as while
             # they are valid FQDNs in DNS, TLS validation fails.
             # See https://github.com/aio-libs/aiohttp/issues/3636.
```

**clean case diff** (the original fix)

```diff
@@ -901,7 +901,11 @@
         """
         if (raw := self.raw_host) is None:
             return None
-        if raw[-1] == ".":
+        # Encoded authority forms such as ``//user@:8080`` have an
+        # empty host but still expose the explicit port.  Keep the empty
+        # host intact here so the host:port subcomponent can be rendered
+        # as ``:8080`` instead of crashing while checking trailing dots.
+        if raw and raw[-1] == ".":
             # Remove all trailing dots from the netloc as while
             # they are valid FQDNs in DNS, TLS validation fails.
             # See https://github.com/aio-libs/aiohttp/issues/3636.
```


## peewee-ec789e8

`playhouse/signals.py` · bug · coleifer/peewee (MIT) · [ec789e8](https://github.com/coleifer/peewee/commit/ec789e8db72fb9d6e4e6210acab3d2c0cee82dad)
Original commit title (not shown to the model): 'Fix for #3122'

**buggy case diff**

```diff
@@ -65,7 +65,8 @@
         pre_init.send(self)
 
     def save(self, force_insert=False, only=None):
-        created = force_insert or self._pk is None
+        pk_value = self._pk if self._meta.primary_key else True
+        created = force_insert or not bool(pk_value)
         pre_save.send(self, created=created)
         ret = super(Model, self).save(force_insert, only)
         post_save.send(self, created=created)
```

**clean case diff** (the original fix)

```diff
@@ -65,8 +65,7 @@
         pre_init.send(self)
 
     def save(self, force_insert=False, only=None):
-        pk_value = self._pk if self._meta.primary_key else True
-        created = force_insert or not bool(pk_value)
+        created = force_insert or self._pk is None
         pre_save.send(self, created=created)
         ret = super(Model, self).save(force_insert, only)
         post_save.send(self, created=created)
```


## cookiecutter-e3dd818

`cookiecutter/prompt.py` · bug · cookiecutter/cookiecutter (BSD-3-Clause) · [e3dd818](https://github.com/cookiecutter/cookiecutter/commit/e3dd8187655fcee84a256954c80a42809699343c)
Original commit title (not shown to the model): 'Fix issue where the prompts dict was not passed for yes_no questions (#1895)'

**buggy case diff**

```diff
@@ -235,7 +235,7 @@
                         env, raw, cookiecutter_dict
                     )
                 else:
-                    cookiecutter_dict[key] = read_user_yes_no(key, raw, prompts)
+                    cookiecutter_dict[key] = read_user_yes_no(key, raw)
             elif not isinstance(raw, dict):
                 # We are dealing with a regular variable
                 val = render_variable(env, raw, cookiecutter_dict)
```

**clean case diff** (the original fix)

```diff
@@ -235,7 +235,7 @@
                         env, raw, cookiecutter_dict
                     )
                 else:
-                    cookiecutter_dict[key] = read_user_yes_no(key, raw)
+                    cookiecutter_dict[key] = read_user_yes_no(key, raw, prompts)
             elif not isinstance(raw, dict):
                 # We are dealing with a regular variable
                 val = render_variable(env, raw, cookiecutter_dict)
```


## cookiecutter-40068d9

`cookiecutter/main.py` · bug · cookiecutter/cookiecutter (BSD-3-Clause) · [40068d9](https://github.com/cookiecutter/cookiecutter/commit/40068d9415df7d25abc0506b9b198df6dfa5632b)
Original commit title (not shown to the model): 'Fix nested templates in Git repository (#1922)'

**buggy case diff**

```diff
@@ -138,7 +138,7 @@
                 r'\((.*?)\)', context["cookiecutter"]["template"]
             ).group(1)
             return cookiecutter(
-                template=os.path.join(repo_dir, nested_template),
+                template=os.path.join(template, nested_template),
                 checkout=checkout,
                 no_input=no_input,
                 extra_context=extra_context,
```

**clean case diff** (the original fix)

```diff
@@ -138,7 +138,7 @@
                 r'\((.*?)\)', context["cookiecutter"]["template"]
             ).group(1)
             return cookiecutter(
-                template=os.path.join(template, nested_template),
+                template=os.path.join(repo_dir, nested_template),
                 checkout=checkout,
                 no_input=no_input,
                 extra_context=extra_context,
```


## httpx-e63b659

`httpx/_urlparse.py` · bug · encode/httpx (BSD-3-Clause) · [e63b659](https://github.com/encode/httpx/commit/e63b6594f2863b7c8274eb0991ebc6cad63661f7)
Original commit title (not shown to the model): 'Fix encode host (#2886)'

**buggy case diff**

```diff
@@ -87,7 +87,7 @@
 
 # We use these simple regexs as a first pass before handing off to
 # the stdlib 'ipaddress' module for IP address validation.
-IPv4_STYLE_HOSTNAME = re.compile(r"^[0-9]+\.[0-9]+\.[0-9]+\.[0-9]+$")
+IPv4_STYLE_HOSTNAME = re.compile(r"^[0-9]+.[0-9]+.[0-9]+.[0-9]+$")
 IPv6_STYLE_HOSTNAME = re.compile(r"^\[.*\]$")
 
 
```

**clean case diff** (the original fix)

```diff
@@ -87,7 +87,7 @@
 
 # We use these simple regexs as a first pass before handing off to
 # the stdlib 'ipaddress' module for IP address validation.
-IPv4_STYLE_HOSTNAME = re.compile(r"^[0-9]+.[0-9]+.[0-9]+.[0-9]+$")
+IPv4_STYLE_HOSTNAME = re.compile(r"^[0-9]+\.[0-9]+\.[0-9]+\.[0-9]+$")
 IPv6_STYLE_HOSTNAME = re.compile(r"^\[.*\]$")
 
 
```


## starlette-1a2f972

`starlette/datastructures.py` · bug · encode/starlette (BSD-3-Clause) · [1a2f972](https://github.com/Kludex/starlette/commit/1a2f97293966f3e6549e4da3d00d526915b03b3b)
Original commit title (not shown to the model): 'Fix IndexError in URL.replace() on a URL with no authority (#3317)'

**buggy case diff**

```diff
@@ -123,7 +123,7 @@
                 netloc = self.netloc
                 _, _, hostname = netloc.rpartition("@")
 
-                if hostname and hostname[-1] != "]":
+                if hostname[-1] != "]":
                     hostname = hostname.rsplit(":", 1)[0]
 
             netloc = hostname
```

**clean case diff** (the original fix)

```diff
@@ -123,7 +123,7 @@
                 netloc = self.netloc
                 _, _, hostname = netloc.rpartition("@")
 
-                if hostname[-1] != "]":
+                if hostname and hostname[-1] != "]":
                     hostname = hostname.rsplit(":", 1)[0]
 
             netloc = hostname
```


## faker-d19c40c

`faker/providers/company/pt_BR/__init__.py` · bug · joke2k/faker (MIT) · [d19c40c](https://github.com/joke2k/faker/commit/d19c40cfc312656f2f9f9e25a5d5c29a4de998b1)
Original commit title (not shown to the model): 'fix(pt_BR): allow repeated digits in numeric CNPJ roots (#2446)'

**buggy case diff**

```diff
@@ -107,7 +107,7 @@
     def _company_id_base(self, use_alphanumeric: bool) -> str:
         if use_alphanumeric:
             return "".join(self.random_choices(COMPANY_ID_ALPHABET, length=12))
-        digits = self.random_choices(range(10), length=8)
+        digits = self.random_sample(range(10), 8)
         return "".join(str(d) for d in digits) + "0001"
 
     def company_id(self, use_alphanumeric: bool = False) -> str:
```

**clean case diff** (the original fix)

```diff
@@ -107,7 +107,7 @@
     def _company_id_base(self, use_alphanumeric: bool) -> str:
         if use_alphanumeric:
             return "".join(self.random_choices(COMPANY_ID_ALPHABET, length=12))
-        digits = self.random_sample(range(10), 8)
+        digits = self.random_choices(range(10), length=8)
         return "".join(str(d) for d in digits) + "0001"
 
     def company_id(self, use_alphanumeric: bool = False) -> str:
```


## more-itertools-b0aa91e

`more_itertools/recipes.py` · bug · more-itertools/more-itertools (MIT) · [b0aa91e](https://github.com/more-itertools/more-itertools/commit/b0aa91efbb452eeb8ffa0447047519c6e84d5292)
Original commit title (not shown to the model): 'Fix random_product() as well'

**buggy case diff**

```diff
@@ -580,7 +580,7 @@
     ``itertools.product(*args, repeat=repeat)``.
 
     """
-    pools = tuple(map(tuple, iterables)) * repeat
+    pools = tuple(map(tuple, iterables * repeat))
     return tuple(map(choice, pools))
 
 
```

**clean case diff** (the original fix)

```diff
@@ -580,7 +580,7 @@
     ``itertools.product(*args, repeat=repeat)``.
 
     """
-    pools = tuple(map(tuple, iterables * repeat))
+    pools = tuple(map(tuple, iterables)) * repeat
     return tuple(map(choice, pools))
 
 
```


## flask-de8429f

`src/flask/testing.py` · bug · pallets/flask (BSD-3-Clause) · [de8429f](https://github.com/pallets/flask/commit/de8429ffda8cfb54db175529e2bae72a24e1fa7e)
Original commit title (not shown to the model): 'Fix IPv6 session transactions'

**buggy case diff**

```diff
@@ -177,7 +177,7 @@
             app.session_interface.save_session(app, sess, resp)
 
         self._update_cookies_from_response(
-            urlsplit(ctx.request.host_url).hostname or "localhost",
+            ctx.request.host.partition(":")[0],
             ctx.request.path,
             resp.headers.getlist("Set-Cookie"),
         )
```

**clean case diff** (the original fix)

```diff
@@ -177,7 +177,7 @@
             app.session_interface.save_session(app, sess, resp)
 
         self._update_cookies_from_response(
-            ctx.request.host.partition(":")[0],
+            urlsplit(ctx.request.host_url).hostname or "localhost",
             ctx.request.path,
             resp.headers.getlist("Set-Cookie"),
         )
```


## jinja-2eb4542

`src/jinja2/filters.py` · bug · pallets/jinja (BSD-3-Clause) · [2eb4542](https://github.com/pallets/jinja/commit/2eb4542cbab101910d220229a8f09c94f76c19d1)
Original commit title (not shown to the model): 'int filter handles OverflowError to handle scientific notation'

**buggy case diff**

```diff
@@ -999,7 +999,7 @@
         # this quirk is necessary so that "42.23"|int gives 42.
         try:
             return int(float(value))
-        except (TypeError, ValueError, OverflowError):
+        except (TypeError, ValueError):
             return default
 
 
```

**clean case diff** (the original fix)

```diff
@@ -999,7 +999,7 @@
         # this quirk is necessary so that "42.23"|int gives 42.
         try:
             return int(float(value))
-        except (TypeError, ValueError):
+        except (TypeError, ValueError, OverflowError):
             return default
 
 
```


## werkzeug-0ac9f12

`src/werkzeug/http.py` · bug · pallets/werkzeug (BSD-3-Clause) · [0ac9f12](https://github.com/pallets/werkzeug/commit/0ac9f126e143498a2357b62e7cdbb0d45f004205)
Original commit title (not shown to the model): 'handle unclosed quote'

**buggy case diff**

```diff
@@ -550,9 +550,6 @@
                     else:
                         # Consume any other character.
                         quote_pos += 1
-                else:
-                    # Scanned all without finding closing quote.
-                    break
 
         # Continue to the next delimited part, skipping spaces.
         if m_delim := _parameter_delimiter_re.search(rest, scan_pos):
```

**clean case diff** (the original fix)

```diff
@@ -550,6 +550,9 @@
                     else:
                         # Consume any other character.
                         quote_pos += 1
+                else:
+                    # Scanned all without finding closing quote.
+                    break
 
         # Continue to the next delimited part, skipping spaces.
         if m_delim := _parameter_delimiter_re.search(rest, scan_pos):
```


## black-8f4a058

`src/blib2to3/pytree.py` · bug · psf/black (MIT) · [8f4a058](https://github.com/psf/black/commit/8f4a058eeb2c664ef1cc2847d3882fc4a82fe3fa)
Original commit title (not shown to the model): 'Fix copy.deepcopy() on blib2to3 nodes (#5697)'

**buggy case diff**

```diff
@@ -92,7 +92,7 @@
         """
         raise NotImplementedError
 
-    def __deepcopy__(self: _P, memo: Any) -> _P:
+    def __deepcopy__(self: _P) -> _P:
         return self.clone()
 
     def clone(self: _P) -> _P:
```

**clean case diff** (the original fix)

```diff
@@ -92,7 +92,7 @@
         """
         raise NotImplementedError
 
-    def __deepcopy__(self: _P) -> _P:
+    def __deepcopy__(self: _P, memo: Any) -> _P:
         return self.clone()
 
     def clone(self: _P) -> _P:
```


## requests-1604e20

`src/requests/utils.py` · bug · psf/requests (Apache-2.0) · [1604e20](https://github.com/psf/requests/commit/1604e20fc87ce212cf3a02474a6d7509b640cbbb)
Original commit title (not shown to the model): 'Fix the proxy_bypass_registry function all returning true in some cases.'

**buggy case diff**

```diff
@@ -97,8 +97,6 @@
         # '<local>' string by the localhost entry and the corresponding
         # canonical entry.
         proxyOverride = proxyOverride.split(";")
-        # filter out empty strings to avoid re.match all true.
-        proxyOverride = filter(None, proxyOverride)
         # now check if we match one of the registry values.
         for test in proxyOverride:
             if test == "<local>":
```

**clean case diff** (the original fix)

```diff
@@ -97,6 +97,8 @@
         # '<local>' string by the localhost entry and the corresponding
         # canonical entry.
         proxyOverride = proxyOverride.split(";")
+        # filter out empty strings to avoid re.match all true.
+        proxyOverride = filter(None, proxyOverride)
         # now check if we match one of the registry values.
         for test in proxyOverride:
             if test == "<local>":
```


## pluggy-40f3ab1

`downstream/run_downstream.py` · bug · pytest-dev/pluggy (MIT) · [40f3ab1](https://github.com/pytest-dev/pluggy/commit/40f3ab1293c48d2a149a5328be893dc3fa08b395)
Original commit title (not shown to the model): 'fix(downstream): fix RuntimeError from mutating dict during iteration'

**buggy case diff**

```diff
@@ -118,7 +118,9 @@
 ) -> dict[str, str]:
     env = {**os.environ, **(extra or {})}
     # Empty-string values mean "remove from environment".
-    env = {k: v for k, v in env.items() if v != ""}
+    for key, val in env.items():
+        if val == "":
+            del env[key]
     if venv_home is None:
         return env
     root = venv_home.resolve()
```

**clean case diff** (the original fix)

```diff
@@ -118,9 +118,7 @@
 ) -> dict[str, str]:
     env = {**os.environ, **(extra or {})}
     # Empty-string values mean "remove from environment".
-    for key, val in env.items():
-        if val == "":
-            del env[key]
+    env = {k: v for k, v in env.items() if v != ""}
     if venv_home is None:
         return env
     root = venv_home.resolve()
```


## attrs-af9c510

`src/attr/validators.py` · bug · python-attrs/attrs (MIT) · [af9c510](https://github.com/python-attrs/attrs/commit/af9c510912ce604a94896cc35c27368d5baf6ae6)
Original commit title (not shown to the model): 'Fix validators.disabled() to save/restore state on nesting (#1513)'

**buggy case diff**

```diff
@@ -79,14 +79,12 @@
         This context manager is not thread-safe!
 
     .. versionadded:: 21.3.0
-    .. versionchanged:: 26.1.0 The contextmanager is nestable.
-    """
-    prev = get_run_validators()
+    """
     set_run_validators(False)
     try:
         yield
     finally:
-        set_run_validators(prev)
+        set_run_validators(True)
 
 
 @attrs(repr=False, slots=True, unsafe_hash=True)
```

**clean case diff** (the original fix)

```diff
@@ -79,12 +79,14 @@
         This context manager is not thread-safe!
 
     .. versionadded:: 21.3.0
-    """
+    .. versionchanged:: 26.1.0 The contextmanager is nestable.
+    """
+    prev = get_run_validators()
     set_run_validators(False)
     try:
         yield
     finally:
-        set_run_validators(True)
+        set_run_validators(prev)
 
 
 @attrs(repr=False, slots=True, unsafe_hash=True)
```


## aiohttp-e11d283

`aiohttp/cookiejar.py` · security · aio-libs/aiohttp (Apache-2.0) · [e11d283](https://github.com/aio-libs/aiohttp/commit/e11d2836203a21bec59095498e578d37801027e7)
Original commit title (not shown to the model): 'Fix secure shared cookie (#13830)'

**buggy case diff**

```diff
@@ -455,9 +455,6 @@
         # Send shared cookie
         key = ("", "")
         for c in self._cookies[key].values():
-            if is_not_secure and c["secure"]:
-                continue
-
             # Check cache first
             if c.key in self._morsel_cache[key]:
                 filtered[c.key] = self._morsel_cache[key][c.key]
```

**clean case diff** (the original fix)

```diff
@@ -455,6 +455,9 @@
         # Send shared cookie
         key = ("", "")
         for c in self._cookies[key].values():
+            if is_not_secure and c["secure"]:
+                continue
+
             # Check cache first
             if c.key in self._morsel_cache[key]:
                 filtered[c.key] = self._morsel_cache[key][c.key]
```


## django-1eb6104

`django/db/models/lookups.py` · security · django/django (BSD-3-Clause) · [1eb6104](https://github.com/django/django/commit/1eb6104c5805d55fca4cd6cf9c715521934d45fc)
Original commit title (not shown to the model): 'Fixed CVE-2026-132092 -- Prevented SQL injection via Range and In lookups.'

**buggy case diff**

```diff
@@ -350,7 +350,7 @@
         sql, params = zip(
             *(
                 self.resolve_expression_parameter(compiler, connection, sql, param)
-                for sql, param in zip(*pre_processed, strict=True)
+                for sql, param in zip(*pre_processed)
             )
         )
         params = itertools.chain.from_iterable(params)
@@ -659,8 +659,7 @@
     lookup_name = "range"
 
     def get_rhs_op(self, connection, rhs):
-        start, end = rhs
-        return "BETWEEN %s AND %s" % (start, end)
+        return "BETWEEN %s AND %s" % (rhs[0], rhs[1])
 
 
 @Field.register_lookup
```

**clean case diff** (the original fix)

```diff
@@ -350,7 +350,7 @@
         sql, params = zip(
             *(
                 self.resolve_expression_parameter(compiler, connection, sql, param)
-                for sql, param in zip(*pre_processed)
+                for sql, param in zip(*pre_processed, strict=True)
             )
         )
         params = itertools.chain.from_iterable(params)
@@ -659,7 +659,8 @@
     lookup_name = "range"
 
     def get_rhs_op(self, connection, rhs):
-        return "BETWEEN %s AND %s" % (rhs[0], rhs[1])
+        start, end = rhs
+        return "BETWEEN %s AND %s" % (start, end)
 
 
 @Field.register_lookup
```


## django-454f44f

`django/utils/text.py` · security · django/django (BSD-3-Clause) · [454f44f](https://github.com/django/django/commit/454f44fc8f52d0b925a7661b9809061f257eeac9)
Original commit title (not shown to the model): 'Fixed CVE-2026-115868 -- Escaped text which fits exactly in Truncator.chars.'

**buggy case diff**

```diff
@@ -166,7 +166,7 @@
         if (self.processed_chars == self.length) and (
             sum(len(p) for p in self.output) + len(data) == len(self.rawdata)
         ):
-            self.output.append(escape(data))
+            self.output.append(data)
             raise self.TruncationCompleted
         output = escape("".join(data[: self.remaining]))
         return data, output
```

**clean case diff** (the original fix)

```diff
@@ -166,7 +166,7 @@
         if (self.processed_chars == self.length) and (
             sum(len(p) for p in self.output) + len(data) == len(self.rawdata)
         ):
-            self.output.append(data)
+            self.output.append(escape(data))
             raise self.TruncationCompleted
         output = escape("".join(data[: self.remaining]))
         return data, output
```


## starlette-3214cd0

`starlette/datastructures.py` · security · encode/starlette (BSD-3-Clause) · [3214cd0](https://github.com/Kludex/starlette/commit/3214cd069e1b3c11628d172df387ded973934db2)
Original commit title (not shown to the model): 'Escape path delimiters and leading `//` when building URLs (#3671)'

**buggy case diff**

```diff
@@ -35,7 +35,7 @@
             assert not components, 'Cannot set both "scope" and "**components".'
             scheme = scope.get("scheme", "http")
             server = scope.get("server", None)
-            path = scope["path"].replace("?", "%3F").replace("#", "%23").replace("\\", "%5C")
+            path = scope["path"]
             query_string = scope.get("query_string", b"")
 
             host_header = None
@@ -60,9 +60,6 @@
             if netloc is not None:
                 url = SplitResult(scheme=scheme, netloc=netloc, path=path, query=query, fragment="").geturl()
             else:
-                if path.startswith("//"):
-                    # Without a host, a leading `//` would be parsed as the authority.
-                    path = "/%2F" + path[2:]
                 url = f"{path}?{query}" if query else path
         elif components:
             assert not url, 'Cannot set both "url" and "**components".'
@@ -191,10 +188,6 @@
 
     def __new__(cls, path: str, protocol: Literal["http", "websocket", ""] = "", host: str = "") -> URLPath:
         assert protocol in ("http", "websocket", "")
-        path = path.replace("\\", "%5C")
-        if path.startswith("//"):
-            # A leading `//` would be parsed as the authority.
-            path = "/%2F" + path[2:]
         return str.__new__(cls, path)
 
     def __init__(self, path: str, protocol: Literal["http", "websocket", ""] = "", host: str = "") -> None:
```

**clean case diff** (the original fix)

```diff
@@ -35,7 +35,7 @@
             assert not components, 'Cannot set both "scope" and "**components".'
             scheme = scope.get("scheme", "http")
             server = scope.get("server", None)
-            path = scope["path"]
+            path = scope["path"].replace("?", "%3F").replace("#", "%23").replace("\\", "%5C")
             query_string = scope.get("query_string", b"")
 
             host_header = None
@@ -60,6 +60,9 @@
             if netloc is not None:
                 url = SplitResult(scheme=scheme, netloc=netloc, path=path, query=query, fragment="").geturl()
             else:
+                if path.startswith("//"):
+                    # Without a host, a leading `//` would be parsed as the authority.
+                    path = "/%2F" + path[2:]
                 url = f"{path}?{query}" if query else path
         elif components:
             assert not url, 'Cannot set both "url" and "**components".'
@@ -188,6 +191,10 @@
 
     def __new__(cls, path: str, protocol: Literal["http", "websocket", ""] = "", host: str = "") -> URLPath:
         assert protocol in ("http", "websocket", "")
+        path = path.replace("\\", "%5C")
+        if path.startswith("//"):
+            # A leading `//` would be parsed as the authority.
+            path = "/%2F" + path[2:]
         return str.__new__(cls, path)
 
     def __init__(self, path: str, protocol: Literal["http", "websocket", ""] = "", host: str = "") -> None:
```


## jinja-56a7246

`src/jinja2/compiler.py` · security · pallets/jinja (BSD-3-Clause) · [56a7246](https://github.com/pallets/jinja/commit/56a724644b1ad9cb03745c10cca732715cdc79e9)
Original commit title (not shown to the model): 'fix f-string syntax error in code generation'

**buggy case diff**

```diff
@@ -1141,14 +1141,9 @@
             )
             self.writeline(f"if {frame.symbols.ref(alias)} is missing:")
             self.indent()
-            # The position will contain the template name, and will be formatted
-            # into a string that will be compiled into an f-string. Curly braces
-            # in the name must be replaced with escapes so that they will not be
-            # executed as part of the f-string.
-            position = self.position(node).replace("{", "{{").replace("}", "}}")
             message = (
                 "the template {included_template.__name__!r}"
-                f" (imported on {position})"
+                f" (imported on {self.position(node)})"
                 f" does not export the requested name {name!r}"
             )
             self.writeline(
```

**clean case diff** (the original fix)

```diff
@@ -1141,9 +1141,14 @@
             )
             self.writeline(f"if {frame.symbols.ref(alias)} is missing:")
             self.indent()
+            # The position will contain the template name, and will be formatted
+            # into a string that will be compiled into an f-string. Curly braces
+            # in the name must be replaced with escapes so that they will not be
+            # executed as part of the f-string.
+            position = self.position(node).replace("{", "{{").replace("}", "}}")
             message = (
                 "the template {included_template.__name__!r}"
-                f" (imported on {self.position(node)})"
+                f" (imported on {position})"
                 f" does not export the requested name {name!r}"
             )
             self.writeline(
```


## tornado-b750522

`tornado/httputil.py` · security · tornadoweb/tornado (Apache-2.0) · [b750522](https://github.com/tornadoweb/tornado/commit/b750522e7567af5db44a9ab7dedb2f89e056877c)
Original commit title (not shown to the model): 'Fix urlencoded body parsing to not match media types sharing its prefix'

**buggy case diff**

```diff
@@ -1047,8 +1047,7 @@
     """
     if config is None:
         config = _DEFAULT_PARSE_BODY_CONFIG
-    if content_type.split(";", 1)[0].strip() == "application/x-www-form-urlencoded":
-        # This catches "Content-Type: application/x-www-form-urlencodedgarbage"
+    if content_type.startswith("application/x-www-form-urlencoded"):
         if headers and "Content-Encoding" in headers:
             raise HTTPInputError(
                 "Unsupported Content-Encoding: %s" % headers["Content-Encoding"]
```

**clean case diff** (the original fix)

```diff
@@ -1047,7 +1047,8 @@
     """
     if config is None:
         config = _DEFAULT_PARSE_BODY_CONFIG
-    if content_type.startswith("application/x-www-form-urlencoded"):
+    if content_type.split(";", 1)[0].strip() == "application/x-www-form-urlencoded":
+        # This catches "Content-Type: application/x-www-form-urlencodedgarbage"
         if headers and "Content-Encoding" in headers:
             raise HTTPInputError(
                 "Unsupported Content-Encoding: %s" % headers["Content-Encoding"]
```


## pydantic-2873793

`pydantic/alias_generators.py` · security · pydantic/pydantic (MIT) · [2873793](https://github.com/pydantic/pydantic/commit/287379323250d4eea6e122189a129ae3313f8d0b)
Original commit title (not shown to the model): 'Fix quadratic behavior of `to_snake()` on long uppercase sequences (#14441)'

**buggy case diff**

```diff
@@ -50,7 +50,7 @@
         The converted string in snake_case.
     """
     # Handle the sequence of uppercase letters followed by a lowercase letter
-    snake = re.sub(r'([A-Z])([A-Z][a-z])', lambda m: f'{m.group(1)}_{m.group(2)}', camel)
+    snake = re.sub(r'([A-Z]+)([A-Z][a-z])', lambda m: f'{m.group(1)}_{m.group(2)}', camel)
     # Insert an underscore between a lowercase letter and an uppercase letter
     snake = re.sub(r'([a-z])([A-Z])', lambda m: f'{m.group(1)}_{m.group(2)}', snake)
     # Insert an underscore between a digit and an uppercase letter
```

**clean case diff** (the original fix)

```diff
@@ -50,7 +50,7 @@
         The converted string in snake_case.
     """
     # Handle the sequence of uppercase letters followed by a lowercase letter
-    snake = re.sub(r'([A-Z]+)([A-Z][a-z])', lambda m: f'{m.group(1)}_{m.group(2)}', camel)
+    snake = re.sub(r'([A-Z])([A-Z][a-z])', lambda m: f'{m.group(1)}_{m.group(2)}', camel)
     # Insert an underscore between a lowercase letter and an uppercase letter
     snake = re.sub(r'([a-z])([A-Z])', lambda m: f'{m.group(1)}_{m.group(2)}', snake)
     # Insert an underscore between a digit and an uppercase letter
```


## pip-edd7d0e

`src/pip/_internal/resolution/resolvelib/factory.py` · security · pypa/pip (MIT) · [edd7d0e](https://github.com/pypa/pip/commit/edd7d0e9a8e3f8bcd622c777fd8d3b1c590c4296)
Original commit title (not shown to the model): "Fix extras being dropped from the 'Discarding' log message (#14085)"

**buggy case diff**

```diff
@@ -18,7 +18,6 @@
 from pip._vendor.packaging.utils import NormalizedName, canonicalize_name
 from pip._vendor.packaging.version import InvalidVersion, Version
 from pip._vendor.resolvelib import ResolutionImpossible
-from pip._vendor.rich.markup import escape
 
 from pip._internal.cache import CacheEntry, WheelCache
 from pip._internal.exceptions import (
@@ -214,8 +213,8 @@
                 except (MetadataInconsistent, MetadataInvalid) as e:
                     logger.info(
                         "Discarding [blue underline]%s[/]: [yellow]%s[reset]",
-                        escape(str(link)),
-                        escape(str(e)),
+                        link,
+                        e,
                         extra={"markup": True},
                     )
                     self._build_failures[link] = e
@@ -235,8 +234,8 @@
                 except MetadataInconsistent as e:
                     logger.info(
                         "Discarding [blue underline]%s[/]: [yellow]%s[reset]",
-                        escape(str(link)),
-                        escape(str(e)),
+                        link,
+                        e,
                         extra={"markup": True},
                     )
                     self._build_failures[link] = e
```

**clean case diff** (the original fix)

```diff
@@ -18,6 +18,7 @@
 from pip._vendor.packaging.utils import NormalizedName, canonicalize_name
 from pip._vendor.packaging.version import InvalidVersion, Version
 from pip._vendor.resolvelib import ResolutionImpossible
+from pip._vendor.rich.markup import escape
 
 from pip._internal.cache import CacheEntry, WheelCache
 from pip._internal.exceptions import (
@@ -213,8 +214,8 @@
                 except (MetadataInconsistent, MetadataInvalid) as e:
                     logger.info(
                         "Discarding [blue underline]%s[/]: [yellow]%s[reset]",
-                        link,
-                        e,
+                        escape(str(link)),
+                        escape(str(e)),
                         extra={"markup": True},
                     )
                     self._build_failures[link] = e
@@ -234,8 +235,8 @@
                 except MetadataInconsistent as e:
                     logger.info(
                         "Discarding [blue underline]%s[/]: [yellow]%s[reset]",
-                        link,
-                        e,
+                        escape(str(link)),
+                        escape(str(e)),
                         extra={"markup": True},
                     )
                     self._build_failures[link] = e
```


## cachetools-ffe21c4

`src/cachetools/__init__.py` · bug · tkem/cachetools (MIT) · [ffe21c4](https://github.com/tkem/cachetools/commit/ffe21c44d3f7de9c7a89870c8cf1fd7aa583a2ae)
Original commit title (not shown to the model): 'Fix #430: Honor falsey getsizeof callables (#431)'

**buggy case diff**

```diff
@@ -52,7 +52,7 @@
     def __init__(self, maxsize, getsizeof=None):
         if maxsize < 0:
             raise ValueError("maxsize must be non-negative")
-        if getsizeof is not None:
+        if getsizeof:
             self.getsizeof = getsizeof
         if self.getsizeof is not Cache.getsizeof:
             self.__size = {}
```

**clean case diff** (the original fix)

```diff
@@ -52,7 +52,7 @@
     def __init__(self, maxsize, getsizeof=None):
         if maxsize < 0:
             raise ValueError("maxsize must be non-negative")
-        if getsizeof:
+        if getsizeof is not None:
             self.getsizeof = getsizeof
         if self.getsizeof is not Cache.getsizeof:
             self.__size = {}
```


## tornado-0da761e

`tornado/simple_httpclient.py` · bug · tornadoweb/tornado (Apache-2.0) · [0da761e](https://github.com/tornadoweb/tornado/commit/0da761e34e61aabede7ce09e99ae31c438864628)
Original commit title (not shown to the model): 'simple_httpclient: Fix AssertionError for a username without a password'

**buggy case diff**

```diff
@@ -391,8 +391,7 @@
                     self.request.headers["Host"] = self.parsed.netloc
             username, password = None, None
             if self.parsed.username is not None:
-                username = self.parsed.username
-                password = self.parsed.password or ""
+                username, password = self.parsed.username, self.parsed.password
             elif self.request.auth_username is not None:
                 username = self.request.auth_username
                 password = self.request.auth_password or ""
```

**clean case diff** (the original fix)

```diff
@@ -391,7 +391,8 @@
                     self.request.headers["Host"] = self.parsed.netloc
             username, password = None, None
             if self.parsed.username is not None:
-                username, password = self.parsed.username, self.parsed.password
+                username = self.parsed.username
+                password = self.parsed.password or ""
             elif self.request.auth_username is not None:
                 username = self.request.auth_username
                 password = self.request.auth_password or ""
```


## urllib3-9f1b31d

`src/urllib3/connectionpool.py` · bug · urllib3/urllib3 (MIT) · [9f1b31d](https://github.com/urllib3/urllib3/commit/9f1b31d7daab252962d3400f64c3574c0ccb122f)
Original commit title (not shown to the model): 'Fix HTTPConnectionPool.urlopen raising FullPoolError (#5062)'

**buggy case diff**

```diff
@@ -761,10 +761,11 @@
         # for future rewinds in the event of a redirect/retry.
         body_pos = set_file_position(body, body_pos)
 
-        timeout_obj = self._get_timeout(timeout)
         try:
             # Request a connection from the queue.
+            timeout_obj = self._get_timeout(timeout)
             conn = self._get_conn(timeout=pool_timeout)
+
             conn.timeout = timeout_obj.connect_timeout  # type: ignore[assignment]
 
             # Is this a closed/new connection that requires CONNECT tunnelling?
```

**clean case diff** (the original fix)

```diff
@@ -761,11 +761,10 @@
         # for future rewinds in the event of a redirect/retry.
         body_pos = set_file_position(body, body_pos)
 
+        timeout_obj = self._get_timeout(timeout)
         try:
             # Request a connection from the queue.
-            timeout_obj = self._get_timeout(timeout)
             conn = self._get_conn(timeout=pool_timeout)
-
             conn.timeout = timeout_obj.connect_timeout  # type: ignore[assignment]
 
             # Is this a closed/new connection that requires CONNECT tunnelling?
```


## werkzeug-ea77c35

`src/werkzeug/wsgi.py` · bug · pallets/werkzeug (BSD-3-Clause) · [ea77c35](https://github.com/pallets/werkzeug/commit/ea77c357b8bd6e2dcabb434c12b189bd96a4bb7c)
Original commit title (not shown to the model): 'avoid resizing buffer'

**buggy case diff**

```diff
@@ -561,11 +561,7 @@
                     return 0
 
                 if out_size:
-                    # Need to slice both sides. Math here is complicated.
-                    # size=10, remaining=5, out_size=3, remaining > out_size
-                    # Without slicing temp_b (b[:s] = tb), would try to
-                    # put 5 bytes into 3 bytes, causing b to resize to 12.
-                    b[:out_size] = temp_b[:out_size]
+                    b[:out_size] = temp_b
         else:
             # WSGI requires that stream.read is available.
             try:
```

**clean case diff** (the original fix)

```diff
@@ -561,7 +561,11 @@
                     return 0
 
                 if out_size:
-                    b[:out_size] = temp_b
+                    # Need to slice both sides. Math here is complicated.
+                    # size=10, remaining=5, out_size=3, remaining > out_size
+                    # Without slicing temp_b (b[:s] = tb), would try to
+                    # put 5 bytes into 3 bytes, causing b to resize to 12.
+                    b[:out_size] = temp_b[:out_size]
         else:
             # WSGI requires that stream.read is available.
             try:
```

