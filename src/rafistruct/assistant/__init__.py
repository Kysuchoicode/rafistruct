"""Access of an assistant program (Claude Desktop) to the open model.

``reading``: the tools that look at the model, its results and its member checks. They never change the model.
Qt-free and without a connection: ``reading.call`` takes the name of a tool and its arguments, and answers with
plain data (dict, list, str, numbers) that can be written as JSON.
"""
