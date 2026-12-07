def ResourceManager():
    # DBConnection
    
    def __init__(self, connection):
       self.connection = connection 
    
    def set_db_connection(self, connection):
        self.connection = connection
    
    def update(self, connection):
        self.connection = connection
        #self.connection = DBConnection() # SuperDBConnecton or MockDbConnection
        connection.connect()
        # Do comething
        connection.update_database()
    pass